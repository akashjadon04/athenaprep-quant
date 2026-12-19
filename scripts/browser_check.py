"""Run a real Chromium browser against a seeded database with Ollama disconnected.

No edits, decisions or batch writes. Run from the repository root after make setup.
"""

import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager

import httpx
from playwright.sync_api import expect, sync_playwright


@contextmanager
def serve():
    # Reserve a second port without a listener to guarantee the offline state.
    with socket.socket() as closed, socket.socket() as site:
        closed.bind(("127.0.0.1", 0))
        site.bind(("127.0.0.1", 0))
        port = site.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        env = dict(
            os.environ,
            LOCAL_DESK="1",
            OLLAMA_URL=f"http://127.0.0.1:{closed.getsockname()[1]}",
        )
        site.close()
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--port",
                str(port),
                "--log-level",
                "error",
            ],
            env=env,
        )
        try:
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError("API exited")
                try:
                    result = httpx.get(url + "/api/desk")
                    result.raise_for_status()
                    assert len(result.json()["questions"]) >= 36, (
                        "Seed the database before browser checks"
                    )
                    break
                except httpx.ConnectError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("API startup timed out")
            assert httpx.get(url + "/api/models").json()["models"] == []
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=15)


def verify(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        errors = []
        t = browser.new_page(viewport={"width": 1440, "height": 960})
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.set_default_timeout(10000)

        def nav(label):
            btn = t.locator(".nav button").filter(has_text=label)
            box = t.locator("aside").bounding_box()
            if not box or box["x"] < 0:
                t.get_by_label("Toggle sidebar").click()
            btn.click()

        def click(label):
            t.get_by_text(label, exact=True).first.click()

        def layout():
            t.evaluate("document.fonts.ready")
            assert t.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth"
            ), t.locator("h1").inner_text()

        t.goto(base)
        expect(t.get_by_text("Inference offline")).to_be_visible()
        layout()
        t.get_by_label("Night theme").click()
        expect(t.locator("html")).to_have_class("night")
        t.get_by_label("Sunset theme").click()
        t.get_by_label("Trace a question", exact=True).click()
        expect(t.locator(".traceSample")).to_be_visible()
        t.locator(".milestone").nth(3).click()
        expect(t.get_by_text("Answer check", exact=True)).to_be_visible()
        t.get_by_label("Replay the path").click()
        expect(t.get_by_text("Reference search", exact=True)).to_be_visible()
        t.keyboard.press("Escape")
        t.get_by_label("Stacked bars", exact=True).click()
        expect(t.locator(".group.stack")).to_have_count(3)
        t.locator(".group").first.hover()
        expect(t.locator(".chartTip")).to_be_visible()
        t.get_by_label("Show flagged", exact=True).click()
        t.get_by_label("Show flagged", exact=True).click()
        t.locator(".ringKey button").last.focus()
        expect(t.locator(".mixRing div")).to_contain_text("Hard")
        t.get_by_text("Question batches", exact=True).click()
        expect(t.locator(".timeline button")).to_have_count(8)
        t.locator(".timeline button").last.focus()
        expect(t.locator(".runReadout")).to_contain_text("Batch")
        t.get_by_label("Recorded load test").select_option("1")
        expect(t.locator(".runReadout")).to_contain_text("71.2s")
        t.get_by_label("Group chart").select_option("Difficulty")
        expect(t.locator(".group label").first).to_have_text("Easy")
        nav("Generation studio")
        expect(t.get_by_text("Waiting for Ollama")).to_be_disabled()
        click("Hard 48")
        assert [int(v.input_value()) for v in t.locator(".matrix input").all()] == [
            0,
            0,
            16,
        ] * 3
        t.get_by_label("Question type", exact=True).select_option("0")
        click("Allow both types")
        click("Balanced 24")
        assert sum(int(v.input_value()) for v in t.locator(".matrix input").all()) == 24
        click("CAT challenge")
        expect(t.locator(".skill-band button")).to_have_count(6)
        t.locator(".skill-band button").last.click()
        click("Next example")
        t.locator(".paper-draft .optgrid button").first.click()
        expect(t.locator(".paper-draft .proof-pills span")).to_have_count(4)
        expect(t.locator(".paper-draft .worked-answer li")).to_have_count(4)
        click("Batch generation")
        nav("Question bank")
        t.keyboard.press("Control+k")
        expect(t.locator(".search input")).to_be_focused()
        t.keyboard.type("QA-005")
        expect(t.locator("tbody tr")).to_have_count(1)
        t.locator("tbody tr").first.click()
        expect(t.locator(".optgrid button")).to_have_count(4)
        click("Inspect without grading")
        expect(t.get_by_text("Validation evidence")).to_be_visible()
        t.set_viewport_size({"width": 820, "height": 1024})
        layout()
        t.set_viewport_size({"width": 390, "height": 844})
        layout()
        t.set_viewport_size({"width": 1440, "height": 960})
        nav("Evaluation lab")
        expect(t.locator(".evidence details")).to_have_count(36)
        t.get_by_label("Defects only").check()
        expect(t.locator(".evidence details")).to_have_count(12)
        click("Hard batch")
        expect(t.locator(".hard-strip button")).to_have_count(48)
        t.get_by_label("Next draft").click()
        expect(t.locator(".hard-record article")).to_contain_text("2 / 48")
        t.get_by_label("Previous draft").click()
        click("Development")
        expect(t.locator(".evidence details")).to_have_count(48)
        t.locator(".evidence details summary").first.click()
        t.set_viewport_size({"width": 390, "height": 844})
        layout()
        t.set_viewport_size({"width": 1440, "height": 960})
        click("Fresh test")
        expect(t.locator(".benchmark")).to_be_visible()
        t.get_by_label("Inspect fresh questions").select_option("Difficulty misses")
        expect(t.locator(".benchmark details")).to_have_count(8)
        click("New types")
        expect(t.locator(".trial-tabs button")).to_have_count(9)
        t.locator(".openBrief summary").click()
        expect(t.get_by_label("Open question brief")).to_be_visible()
        expect(t.get_by_role("button", name="Free-form trial")).to_have_class("picked")
        t.locator(".openBrief summary").click()
        t.locator(".cellGrid button:not(:disabled)").first.click()
        expect(t.get_by_text("Clear filter", exact=False)).to_be_visible()
        t.get_by_text("Clear filter", exact=False).click()
        t.set_viewport_size({"width": 390, "height": 844})
        layout()
        t.set_viewport_size({"width": 1440, "height": 960})
        click("Show issues only")
        expect(t.locator(".transfer details").first).to_be_visible()
        click("Worked bank")
        expect(t.locator(".study details")).to_have_count(84)
        t.get_by_label("Study topic").select_option("New methods")
        expect(t.locator(".study details")).to_have_count(48)
        t.get_by_label("Find a worked question").fill("rhombus")
        expect(t.locator(".study details")).to_have_count(1)
        with t.expect_download() as download:
            click("Download selection")
        import json

        assert json.loads(download.value.path().read_text())[0]["skill"] == "Rhombus"
        click("Original audit")
        t.get_by_role("button", name="Hard target, Medium assessed, 4 drafts").click()
        expect(t.locator(".lab details")).to_have_count(4)
        t.get_by_label("Filter first attempts").select_option("Missed issues")
        expect(t.locator(".lab details")).to_have_count(4)
        t.locator(".lab summary").first.click()
        expect(t.get_by_text("Needs correction").first).to_be_visible()
        click("Retrieval")
        expect(t.locator(".lab details")).to_have_count(1 + 4 + 18)
        click("Look up")
        expect(t.locator(".result-note")).to_contain_text("Relevance")
        expect(t.locator(".lookup .scope-row")).to_have_count(30)
        t.locator(".lab summary").nth(1).click()
        expect(t.locator(".lab details").nth(1).locator(".entry")).to_have_count(24)
        click("Validator")
        t.locator(".lab summary").first.click()
        expect(t.locator(".lab details").first.locator(".entry")).to_have_count(18)
        click("Models")
        expect(t.locator(".lab .entry")).to_have_count(2)
        click("Samples")
        expect(t.locator(".lab details")).to_have_count(24)
        nav("Practice room")
        t.get_by_text("Start timed set", exact=True).click()
        t.locator(".optgrid button").first.click()
        click("Mark for review")
        click("Next")
        nav("Overview")
        nav("Practice room")
        expect(t.get_by_text("1 answered · 1 marked")).to_be_visible()
        click("Submit for scoring")
        expect(t.get_by_text("Worked solution", exact=False).first).to_be_visible()
        nav("Validation bench")
        expect(t.locator(".journey")).to_have_count(2)
        expect(t.locator(".witness b")).to_have_count(2)
        t.get_by_label("Inspect stop for Equal distances").click()
        expect(t.locator(".journey").first).to_contain_text("Stopped")
        t.get_by_label("Journey clock").focus()
        t.keyboard.press("End")
        click("Replay")
        click("Pause")
        click("Restore equal distances")
        expect(t.locator(".witness b")).to_have_count(1)
        click("Wrong key")
        expect(t.get_by_role("heading", name="Wrong key")).to_be_visible()
        click("Edit your own")
        t.get_by_label("Choice 1", exact=True).fill("no number")
        click("Run validation")
        expect(t.get_by_role("heading", name="Invalid option")).to_be_visible()
        t.set_viewport_size({"width": 390, "height": 844})
        layout()
        click("Missing condition")
        expect(t.locator(".journey")).to_have_count(2)
        layout()
        t.set_viewport_size({"width": 1440, "height": 960})
        nav("Releases")
        expect(t.get_by_role("heading", name="Release history")).to_be_visible()
        nav("Overview")
        t.set_viewport_size({"width": 390, "height": 844})
        layout()
        nav("Evaluation lab")
        click("Original audit")
        expect(t.locator(".lab details")).to_have_count(36)
        layout()
        t.emulate_media(reduced_motion="reduce")
        nav("Overview")
        expect(t.locator(".summit")).to_be_visible()
        assert (
            t.locator(".vista").evaluate("(e)=>getComputedStyle(e).transform") == "none"
        )
        layout()
        mobile = browser.new_page(
            viewport={"width": 390, "height": 844},
            has_touch=True,
            is_mobile=True,
            reduced_motion="reduce",
        )
        mobile.goto(base)
        mobile.get_by_label("Trace a question", exact=True).tap()
        mobile.locator(".milestone").last.tap()
        expect(mobile.get_by_text("Nearest question", exact=True)).to_be_visible()
        mobile.get_by_label("Close question trace").tap()
        mobile.get_by_role("button", name="Review queue").tap()
        mobile.locator("tbody tr").first.tap()
        expect(mobile.get_by_text("Student view")).to_be_visible()
        mobile.get_by_text("Inspect without grading").tap()
        expect(mobile.locator(".formula")).to_be_visible()
        mobile.close()
        assert not errors, errors
        browser.close()
        print(
            "Passed offline browser checks, all eight pages and desktop, tablet and phone layouts."
        )


if __name__ == "__main__":
    with serve() as url:
        verify(url)
