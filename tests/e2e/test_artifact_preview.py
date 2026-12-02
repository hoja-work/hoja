"""Browser checks for the in-app artifact preview popup (images and PDFs).

Clicking an attachment must open a popup over the task instead of navigating to the
hosted file, at half screen first and fullscreen on request.
"""

from __future__ import annotations

import base64
import json
import urllib.request

import pytest
from playwright.sync_api import sync_playwright

from tests.e2e.conftest import TOKEN, _sign_in

# A 1x1 PNG and the smallest PDF a viewer will open.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)
PDF = (
    b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n"
    b"trailer<</Root 1 0 R>>\n%%EOF\n"
)
VIEWPORT = {"width": 1280, "height": 800}


def _gql(base, query, variables=None):
    req = urllib.request.Request(
        f"{base}/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"},
    )
    body = json.loads(urllib.request.urlopen(req, timeout=10).read())
    assert "errors" not in body, body
    return body["data"]


def _upload(page, base, name, mime, data):
    r = page.request.post(
        f"{base}/api/uploads",
        headers={"Authorization": f"Bearer {TOKEN}"},
        multipart={"file": {"name": name, "mimeType": mime, "buffer": data}},
    )
    assert r.ok, r.text()
    return r.json()["url"]


@pytest.fixture
def task_with_artifacts(server):
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as exc:  # Chromium not installed locally
            pytest.skip(f"Chromium unavailable: {exc}")
        context = browser.new_context(viewport=VIEWPORT)
        page = context.new_page()
        _sign_in(page, server)
        created = _gql(server, 'mutation{issueCreate(input:{title:"Artifacts",teamId:"ENG"}){issue{id identifier}}}')
        issue = created["issueCreate"]["issue"]
        urls = {
            "shot.png": _upload(page, server, "shot.png", "image/png", PNG),
            "spec.pdf": _upload(page, server, "spec.pdf", "application/pdf", PDF),
        }
        for title, url in urls.items():
            _gql(
                server,
                "mutation($i:AttachmentCreateInput!){attachmentCreate(input:$i){success}}",
                {"i": {"issueId": issue["id"], "url": url, "title": title}},
            )
        page.goto(f"{server}/workspace/issue/{issue['identifier']}")
        page.get_by_role("link", name="shot.png").wait_for(timeout=15000)
        yield server, context, page, urls, issue["identifier"]
        browser.close()


def _no_navigation(context, page, task_url):
    assert page.url == task_url, "the preview navigated away from the task"
    assert len(context.pages) == 1, "the preview opened another tab"


def test_image_opens_in_a_popup_with_half_and_fullscreen(task_with_artifacts) -> None:
    server, context, page, urls, _ident = task_with_artifacts
    task_url = page.url
    page.get_by_role("link", name="shot.png").click()
    popup = page.get_by_test_id("artifact-preview")
    popup.wait_for(timeout=10000)
    assert popup.get_attribute("data-size") == "half"
    assert popup.locator("img").get_attribute("src") == urls["shot.png"]
    box = popup.bounding_box()
    assert abs(box["width"] - VIEWPORT["width"] / 2) <= 2 and abs(box["height"] - VIEWPORT["height"]) <= 2
    _no_navigation(context, page, task_url)

    page.get_by_role("button", name="Show fullscreen").click()
    assert popup.get_attribute("data-size") == "full"
    box = popup.bounding_box()
    assert abs(box["width"] - VIEWPORT["width"]) <= 2 and abs(box["height"] - VIEWPORT["height"]) <= 2

    page.get_by_role("button", name="Show at half screen").click()
    assert popup.get_attribute("data-size") == "half"

    # The hosted URL stays one explicit action away.
    link = popup.get_by_role("link", name="Open in new tab")
    assert link.get_attribute("href") == urls["shot.png"]
    assert link.get_attribute("target") == "_blank"
    _no_navigation(context, page, task_url)


def test_pdf_renders_in_the_popup_from_an_authenticated_fetch(task_with_artifacts) -> None:
    server, context, page, urls, _ident = task_with_artifacts
    task_url = page.url
    page.get_by_role("link", name="spec.pdf").click()
    popup = page.get_by_test_id("artifact-preview")
    frame = popup.locator("iframe")
    frame.wait_for(timeout=10000)
    # Uploads refuse framing (X-Frame-Options, sandbox CSP), so the viewer is fed a blob: URL.
    assert frame.get_attribute("src").startswith("blob:")
    page.get_by_role("button", name="Show fullscreen").click()
    assert popup.get_attribute("data-size") == "full"
    _no_navigation(context, page, task_url)


def test_popup_dismisses_with_escape_outside_click_and_close_button(task_with_artifacts) -> None:
    _server, _context, page, _urls, _ident = task_with_artifacts
    popup = page.get_by_test_id("artifact-preview")
    link = page.get_by_role("link", name="shot.png")

    link.click()
    popup.wait_for(timeout=10000)
    page.keyboard.press("Escape")
    popup.wait_for(state="detached", timeout=5000)

    link.click()
    popup.wait_for(timeout=10000)
    page.mouse.click(20, 400)  # the dimmed area left of the half-screen panel
    popup.wait_for(state="detached", timeout=5000)

    link.click()
    popup.wait_for(timeout=10000)
    page.get_by_role("button", name="Close preview").click()
    popup.wait_for(state="detached", timeout=5000)

    # Each artifact opens at half screen, whatever the last one used.
    link.click()
    popup.wait_for(timeout=10000)
    page.get_by_role("button", name="Show fullscreen").click()
    page.get_by_role("button", name="Close preview").click()
    link.click()
    popup.wait_for(timeout=10000)
    assert popup.get_attribute("data-size") == "half"
