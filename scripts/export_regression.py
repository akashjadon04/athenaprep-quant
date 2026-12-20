"""Local browser contract tests for AthenaPrep batch and release downloads."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

from scripts.recheck import external


def read_export(page, label):
    with page.expect_download(timeout=15000) as capture:
        page.get_by_role("button", name=label).click()
    download = capture.value
    assert download.failure() is None
    return download.suggested_filename, download.path()


def exercise(browser, base, destination, number, width):
    context = browser.new_context(
        viewport={"width": width, "height": 890},
        reduced_motion="reduce",
        accept_downloads=True,
    )
    try:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(12000)
        click = lambda name: page.get_by_role("button", name=name, exact=True).click()
        def nav(label):
            control = page.locator(".nav button").filter(has_text=label)
            if not control.is_visible():
                click("Toggle sidebar")
            control.click()

        page.goto(base + "#challenge")
        click("Plan a local batch")
        count = 24 if number % 2 else 48
        if number == 1:
            page.get_by_label("Select a skill").select_option("16")
            page.get_by_label("Question type").select_option("1")
            page.get_by_label("Percentages Hard").fill("5")
            page.get_by_label("Local model").select_option("athena:9b")
            page.get_by_label("Retrieval", exact=True).select_option("Dense")
            page.get_by_label("Editorial focus").fill("use airbase scenerios")
            count = 5
        else:
            click("Balanced 24" if count == 24 else "Hard 48")
        expect(page.get_by_text("This downloads a configuration", exact=False)).to_be_visible()
        filename, path = read_export(page, "Download batch settings (JSON)")
        assert filename == "athena-batch.json"
        batch = json.loads(path.read_bytes())
        assert sum(batch["grid"]) == count
        assert set(batch) == {"grid", "model", "mode", "focus", "key", "skill", "variant"}
        assert "questions" not in batch
        if number == 1:
            assert batch["grid"] == [0] * 8 + [5]
            assert [batch[k] for k in ("skill", "variant", "model", "mode", "focus")] == [
                16, 1, "athena:9b", "Dense", "use airbase scenerios"
            ]

        click("Generate one question here")
        with page.expect_response(
            lambda r: r.request.method == "POST" and r.url.endswith("/api/challenge"),
            timeout=90000,
        ) as result:
            page.locator(".paper-draft").get_by_role("button", name="Generate live").click()
        response = result.value
        assert response.ok, response.text()[:240]
        item = response.json()
        index = item["options"].index(external(item["stem"]))
        assert item["key"] == index
        click("Review draft")
        page.locator("tbody tr").first.click()
        expect(page.locator(".split.review")).to_contain_text(item["stem"])
        page.locator(".optgrid button").nth(index).click()
        page.get_by_label("Your difficulty assessment").select_option("Hard")
        click("Reveal solution")
        expect(page.get_by_role("button", name="Approve revision")).to_be_disabled()
        for button in page.get_by_role("button", name="Strong", exact=True).all():
            button.click()
        page.get_by_label("Review note").fill("Local export regression check.")
        click("Approve revision")
        page.locator(".beginReview").wait_for()
        nav("Releases")
        page.get_by_role("radio", name="Custom").check()
        page.get_by_role("spinbutton", name="Custom question count").fill("1")
        click("Create 1-question paper")
        page.get_by_text("Direct PDF and JSON downloads", exact=True).click()
        page.get_by_text("student JSON", exact=True).wait_for()
        page.reload()
        page.get_by_text("Direct PDF and JSON downloads", exact=True).click()

        for kind in ("student", "instructor"):
            filename, path = read_export(page, kind + " JSON")
            assert filename.endswith(kind + ".json")
            (row,) = json.loads(path.read_bytes())
            assert row["stem"] == item["stem"] and len(row["options"]) == 4
            if kind == "student":
                assert set(row) == {"id", "stem", "options", "unit"}
            else:
                assert row["key"] == index and row["steps"] == item["steps"]
                flags = row["validation"]
                assert flags["option_fits"][index] and sum(flags["option_fits"]) == 1
                assert flags["notes"]

        for kind in ("question", "answer"):
            label = re.compile(
                r"student PDF|question sheet" if kind == "question" else r"instructor PDF|answer sheet",
                re.I,
            )
            filename, path = read_export(page, label)
            pdf = path.read_bytes()
            assert filename.endswith(".pdf") and pdf.startswith(b"%PDF-")
            out = destination / f"run-{number}-{kind}-sheet.pdf"
            out.write_bytes(pdf)
            words = subprocess.check_output(["pdftotext", str(out), "-"], text=True)
            normalized = " ".join(words.split())
            assert "athenaprep" in normalized.casefold()
            assert "straight course" in normalized
            if kind == "question":
                assert not re.search(r"worked solution|correct answer|key table", normalized, re.I)
                assert "closes" not in normalized
            else:
                assert re.search(r"worked|answer key|solution", normalized, re.I)
                assert "closes" in normalized

        nav("Question bank")
        page.locator("tbody tr").first.click()
        click("Inspect without grading")
        page.get_by_label("Review note").fill("Verify revoked files are not offered again.")
        click("Withdraw")
        page.locator(".facets").wait_for()
        nav("Releases")
        expect(page.get_by_text("Withdrawn", exact=True)).to_be_visible()
        for pattern in (r"student JSON", r"instructor JSON", r"student PDF|question sheet", r"instructor PDF|answer sheet"):
            expect(page.get_by_role("button", name=re.compile(pattern, re.I))).to_have_count(0)
        assert not errors, errors
        print(f"PASS {number} ({width}px): batch, independent solve, review, both JSONs, both PDFs, withdrawal")
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?", default="http://127.0.0.1:8766/")
    parser.add_argument("--destination", type=Path, default=Path(".state/export-regression"))
    args = parser.parse_args()
    if urlparse(args.url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        parser.error("Use a localhost URL; this exercise creates test drafts.")
    args.destination.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("ATHENA_TEST_CHROMIUM"))
        for number, width in enumerate((1440, 1280, 1024, 900), 1):
            exercise(browser, args.url, args.destination, number, width)
        browser.close()


if __name__ == "__main__":
    main()
