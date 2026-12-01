"""The CLI speaks the names Hoja Cloud serves after ADR-007 P5, and hoja-serve answers them.

Hoja Cloud deleted the Linear-shaped ``issue*`` and ``customView*`` GraphQL names, so every
operation the CLI sends must use the ``task*``/``view`` spelling. The same CLI also talks to a
self-hosted ``hoja-serve``, so each operation must validate against this repository's schema
too, and the members Cloud renamed (``TaskLabelPayload.label``, ``taskDecisions(taskId:)``,
``TaskDecisionCreateInput.taskId``) must work here end to end.

ADR-007 P8 then renamed ``issueId`` -> ``taskId`` and ``View.issues`` -> ``View.tasks``. Cloud
keeps five old spellings only as deprecated, temporary aliases (``CommentCreateInput.issueId``,
``AttachmentCreateInput.issueId``, ``uploadMedia(issueId:)``, ``View.issues``/``ViewPreview.issues``
and the ``issueId`` key of the REST upload bodies), so the CLI must send none of them.
"""

from __future__ import annotations

import re

import pytest

pytest.importorskip("ariadne")
pytest.importorskip("sqlalchemy")
pytest.importorskip("starlette")

from pathlib import Path
from typing import Any

from graphql import FieldNode, ObjectFieldNode, OperationDefinitionNode, parse, validate, visit
from graphql.language import Visitor
from sqlalchemy import select
from starlette.testclient import TestClient

from hoja.commands import task as task_cmd
from hoja.graphql import mutations, queries
from hoja_server.app import create_app
from hoja_server.db import make_engine, migrate, seed_tenant, team
from hoja_server.resolvers import build_schema

TOKEN = "cli-wire-names-token"

# Root fields Hoja Cloud no longer serves (ADR-007 P5): an issue* name with a task* twin,
# and the Linear-shaped saved-view roots.
REMOVED_ROOT = re.compile(r"^(issue[A-Z]?\w*|searchIssues|myIssueActivity|customViews?\w*)$")


def _operations() -> dict[str, str]:
    ops: dict[str, str] = {}
    for module in (queries, mutations):
        for name, value in vars(module).items():
            if name.isupper() and isinstance(value, str) and re.search(r"\b(query|mutation)\b", value):
                ops[f"{module.__name__}.{name}"] = value
    ops["hoja.commands.task.SIMILAR_CORPUS"] = task_cmd.SIMILAR_CORPUS
    return ops


OPERATIONS = _operations()

# Roots whose ``issues`` member is a P8 compat alias on Cloud (View.issues, ViewPreview.issues).
VIEW_ROOTS = {"view", "viewPreview"}


def _p8_aliases(document: str) -> list[str]:
    """The deprecated P8 spellings an operation document uses."""
    found: list[str] = []

    class _Walk(Visitor):
        def enter_field(self, node: FieldNode, *_args: object) -> None:
            if node.name.value == "uploadMedia" and any(a.name.value == "issueId" for a in node.arguments or ()):
                found.append("uploadMedia(issueId:)")
            if node.name.value in VIEW_ROOTS and node.selection_set:
                for sel in node.selection_set.selections:
                    if isinstance(sel, FieldNode) and sel.name.value == "issues":
                        found.append(f"{node.name.value}.issues")

        def enter_object_field(self, node: ObjectFieldNode, *_args: object) -> None:
            if node.name.value == "issueId":
                found.append("input literal issueId")

    visit(parse(document), _Walk())
    return found


@pytest.fixture(scope="module")
def schema():
    return build_schema()


@pytest.mark.parametrize("name", sorted(OPERATIONS))
def test_operation_uses_no_removed_root_field(name):
    doc = parse(OPERATIONS[name])
    roots = [
        sel.name.value
        for op in doc.definitions
        if isinstance(op, OperationDefinitionNode)
        for sel in op.selection_set.selections
    ]
    assert roots, name
    assert not [r for r in roots if REMOVED_ROOT.match(r)], (name, roots)


@pytest.mark.parametrize("name", sorted(OPERATIONS))
def test_operation_uses_no_p8_compat_alias(name: str) -> None:
    assert _p8_aliases(OPERATIONS[name]) == [], name


def test_p8_alias_check_catches_each_alias() -> None:
    assert _p8_aliases('query { view(id: "x") { issues { nodes { id } } } }') == ["view.issues"]
    assert _p8_aliases('query { viewPreview(kind: "issue") { issues { nodes { id } } } }') == [
        "viewPreview.issues"]
    assert _p8_aliases('mutation { uploadMedia(issueId: "A-1", data: "") { url } }') == [
        "uploadMedia(issueId:)"]
    assert _p8_aliases('mutation { commentCreate(input: {issueId: "A-1", body: "x"}) { success } }') == [
        "input literal issueId"]


# Inputs (CommentCreateInput, AttachmentCreateInput) and REST upload bodies are built as Python
# dicts, not GraphQL literals, so the CLI's source must not spell the deprecated key either.
ISSUE_ID_KEY = re.compile(r"""["']issueId["']\s*:""")


def test_cli_source_sends_no_issue_id_key() -> None:
    package = Path(__file__).resolve().parents[1] / "hoja"
    offenders = [
        f"{path.relative_to(package.parent)}:{lineno}"
        for path in sorted(package.rglob("*.py"))
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if ISSUE_ID_KEY.search(line)
    ]
    assert offenders == []


@pytest.mark.parametrize("name", sorted(OPERATIONS))
def test_operation_validates_against_hoja_serve(schema, name):
    errors = [e.message for e in validate(schema, parse(OPERATIONS[name]))]
    assert errors == [], (name, errors)


@pytest.fixture()
def client(tmp_path):
    db = tmp_path / "wire.db"
    engine = make_engine(db)
    migrate(engine)
    seeded = seed_tenant(engine, org_name="W", org_url_key="w", token=TOKEN, demo_issues=False)
    with engine.connect() as conn:
        tid = conn.execute(select(team.c.id).where(team.c.organization_id == seeded["org_id"])).scalar()
    with TestClient(create_app(str(db), open_mode=False)) as c:
        yield c, tid


def _ok(c: TestClient, query: str, variables: dict[str, Any] | None = None,
        operation: str | None = None) -> dict[str, Any]:
    body = c.post("/graphql", headers={"Authorization": f"Bearer {TOKEN}"},
                  json={"query": query, "variables": variables or {}, "operationName": operation}).json()
    assert "errors" not in body, body
    data: dict[str, Any] = body["data"]
    return data


def test_cli_label_create_reads_label_member(client):
    c, tid = client
    data = _ok(c, mutations.LABEL_CREATE, {"input": {"name": "wire", "teamId": tid}})
    assert data["taskLabelCreate"]["success"] is True
    assert data["taskLabelCreate"]["label"]["name"] == "wire"


def test_cli_decisions_use_task_id(client):
    c, tid = client
    created = _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "Decide"}})
    ident = created["taskCreate"]["task"]["identifier"]
    asked = _ok(c, mutations.DECISION_CREATE, {"input": {"taskId": ident, "question": "Ship it?"}})
    decision = asked["taskDecisionCreate"]["decision"]
    listed = _ok(c, queries.ISSUE_DECISIONS, {"taskId": ident})["taskDecisions"]
    assert [d["id"] for d in listed] == [decision["id"]]


def test_cli_view_rows_run_on_hoja_serve(client):
    c, tid = client
    _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "Row"}})
    _ok(c, 'mutation { viewCreate(input: {name: "Everything", kind: "issue"}) { success } }')
    views = _ok(c, queries.ISSUE_VIEWS)["views"]
    view_id = next(v["id"] for v in views if v["name"] == "Everything")
    # The CLI's --view filter is in the view grammar, which View.tasks parses.
    rows = _ok(c, queries.VIEW_ISSUES, {"id": view_id, "first": 10,
                                        "filter": {"title": {"contains": "Row"}}})["view"]["tasks"]["nodes"]
    assert [r["title"] for r in rows] == ["Row"]
    # The old member returns the same rows for clients that still read it.
    old = _ok(c, 'query($id: String!) { view(id: $id) { issues(first: 10) { nodes { title } } } }',
              {"id": view_id})["view"]["issues"]["nodes"]
    assert [r["title"] for r in old] == ["Row"]
    preview = _ok(c, 'query { viewPreview(kind: "issue") { tasks { nodes { title } } } }')
    assert [r["title"] for r in preview["viewPreview"]["tasks"]["nodes"]] == ["Row"]


def test_cli_comment_uses_task_id(client: tuple[TestClient, str]) -> None:
    c, tid = client
    ident = _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "Talk"}})["taskCreate"]["task"]["identifier"]
    made = _ok(c, mutations.COMMENT_CREATE, {"input": {"taskId": ident, "body": "hello"}})
    assert made["commentCreate"]["success"] is True
    assert made["commentCreate"]["comment"]["body"] == "hello"


def test_attachment_create_accepts_task_id(client: tuple[TestClient, str]) -> None:
    c, tid = client
    ident = _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "Link"}})["taskCreate"]["task"]["identifier"]
    made = _ok(c, 'mutation($i: AttachmentCreateInput!) { attachmentCreate(input: $i) { success attachment { url } } }',
               {"i": {"taskId": ident, "url": "https://example.test/a", "title": "A"}})
    assert made["attachmentCreate"] == {"success": True, "attachment": {"url": "https://example.test/a"}}


@pytest.mark.parametrize("mutation, extra", [
    ("commentCreate(input: $i) { success }", {"body": "x"}),
    ("attachmentCreate(input: {taskId: $t, issueId: $o, url: \"https://example.test/b\", title: \"B\"}) { success }", None),
])
def test_disagreeing_task_id_and_issue_id_are_refused(
    client: tuple[TestClient, str], mutation: str, extra: dict[str, str] | None,
) -> None:
    c, tid = client
    a = _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "A"}})["taskCreate"]["task"]["identifier"]
    b = _ok(c, mutations.ISSUE_CREATE, {"input": {"teamId": tid, "title": "B"}})["taskCreate"]["task"]["identifier"]
    if extra is not None:
        query, variables = (f"mutation($i: CommentCreateInput!) {{ {mutation} }}",
                            {"i": {"taskId": a, "issueId": b, **extra}})
    else:
        query, variables = f"mutation($t: String, $o: String) {{ {mutation} }}", {"t": a, "o": b}
    body = c.post("/graphql", headers={"Authorization": f"Bearer {TOKEN}"},
                  json={"query": query, "variables": variables}).json()
    assert body.get("errors"), body
    assert "not both" in body["errors"][0]["message"]


def test_attachment_create_needs_a_task(client: tuple[TestClient, str]) -> None:
    c, _tid = client
    body = c.post("/graphql", headers={"Authorization": f"Bearer {TOKEN}"}, json={
        "query": 'mutation { attachmentCreate(input: {url: "https://example.test/c", title: "C"}) { success } }'}).json()
    assert body.get("errors") and "taskId is required" in body["errors"][0]["message"], body
