"""The CLI speaks the names Hoja Cloud serves after ADR-007 P5, and hoja-serve answers them.

Hoja Cloud deleted the Linear-shaped ``issue*`` and ``customView*`` GraphQL names, so every
operation the CLI sends must use the ``task*``/``view`` spelling. The same CLI also talks to a
self-hosted ``hoja-serve``, so each operation must validate against this repository's schema
too, and the members Cloud renamed (``TaskLabelPayload.label``, ``taskDecisions(taskId:)``,
``TaskDecisionCreateInput.taskId``) must work here end to end.
"""

from __future__ import annotations

import re

import pytest

pytest.importorskip("ariadne")
pytest.importorskip("sqlalchemy")
pytest.importorskip("starlette")

from graphql import OperationDefinitionNode, parse, validate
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


def _ok(c, query, variables=None, operation=None):
    body = c.post("/graphql", headers={"Authorization": f"Bearer {TOKEN}"},
                  json={"query": query, "variables": variables or {}, "operationName": operation}).json()
    assert "errors" not in body, body
    return body["data"]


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
    # The CLI's --view filter is in the view grammar, which View.issues parses.
    rows = _ok(c, queries.VIEW_ISSUES, {"id": view_id, "first": 10,
                                        "filter": {"title": {"contains": "Row"}}})["view"]["issues"]["nodes"]
    assert [r["title"] for r in rows] == ["Row"]
