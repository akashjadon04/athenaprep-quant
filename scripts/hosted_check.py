"""Exercise a real deployed build in isolated browser tabs. No account needed."""

import json
import sys

import fitz

from playwright.sync_api import expect, sync_playwright

from scripts.recheck import external


def exercise(url):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(reduced_motion="reduce")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "response",
            lambda r: errors.append((r.url, r.status)) if r.status >= 400 else None,
        )
        page.set_default_timeout(12000)

        def nav(label):
            page.locator(".nav button").filter(has_text=label).click()

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        page.goto(url + "#challenge")
        with page.expect_response(
            lambda r: r.request.method == "POST" and r.url.endswith("/api/challenge"),
            timeout=80000,
        ) as result:
            page.locator(".paper-draft").get_by_role(
                "button", name="Generate live"
            ).click()
        response = result.value
        assert response.ok, response.text()[:150]
        item = response.json()
        value = external(item["stem"])
        index = item["options"].index(value)
        assert index == item["key"]
        click("Review draft")
        page.locator("tbody tr").first.click()
        expect(page.locator(".split.review")).to_contain_text(item["stem"])
        page.locator(".optgrid button").nth(index).click()
        page.get_by_label("Your difficulty assessment").select_option("Hard")
        click("Reveal solution")
        expect(page.get_by_role("button", name="Approve revision")).to_be_disabled()
        for i in range(3):
            page.get_by_role("button", name="Strong", exact=True).nth(i).click()
        page.get_by_label("Review note").fill(
            "Isolated browser test of the release controls."
        )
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
            with page.expect_download() as export:
                click(kind + " JSON")
            (row,) = json.loads(export.value.path().read_text())
            assert row["stem"] == item["stem"]
            if kind == "student":
                assert set(row) == {"id", "stem", "options", "unit"}
            else:
                assert row["key"] == index and row["steps"] == item["steps"]
            with page.expect_download() as pdf_export:
                click(kind + " PDF")
            assert pdf_export.value.suggested_filename == f"athena-1-{kind}.pdf"
            with fitz.open(pdf_export.value.path()) as PDF:
                assert len(PDF) >= 1
                assert abs(PDF[0].rect.width - 595.28) < 1
                content = " ".join(
                    " ".join(sheet.get_text().split()) for sheet in PDF
                )
            if kind == "student":
                assert "Student question sheet" in content
                assert "Correct answer" not in content and "WORKED SOLUTION" not in content
            else:
                assert "Instructor answer sheet" in content
                assert "Correct answer" in content and "WORKED SOLUTION" in content
                assert " ".join(item["steps"][0].split()) in content
        print(
            "Verified live writing, independent solution, approval, persistence and all four PDF/JSON exports"
        )
        isolated = page.context.new_page()
        isolated.goto(url + "#releases")
        expect(isolated.get_by_text("No releases yet")).to_be_visible()
        isolated.close()
        nav("Question bank")
        page.locator("tbody tr").first.click()
        click("Inspect without grading")
        page.get_by_label("Review note").fill("Withdrawal test")
        click("Withdraw")
        page.locator(".facets").wait_for()
        nav("Releases")
        expect(page.locator(".dispatch")).to_be_visible()
        expect(page.get_by_text("Withdrawn", exact=True)).to_be_visible()
        expect(page.get_by_text("student JSON")).to_have_count(0)
        expect(page.get_by_text("student PDF")).to_have_count(0)
        nav("Practice room")
        click("Start timed set")
        page.locator(".optgrid button").first.click()
        click("Submit for scoring")
        expect(page.get_by_text("Worked solution", exact=False).first).to_be_visible()
        nav("Validation bench")
        click("Replay")
        click("Pause")
        page.get_by_label("Inspect stop for Equal distances").click()
        expect(page.locator(".journey").first).to_contain_text("Stopped")
        click("Restore equal distances")
        expect(page.locator(".witness b")).to_have_count(1)
        click("Wrong key")
        expect(page.get_by_role("heading", name="Wrong key")).to_be_visible()
        click("Edit your own")
        page.get_by_label("Choice 1", exact=True).fill("378/1")
        click("Run validation")
        expect(page.get_by_role("heading", name="Equivalent options")).to_be_visible()
        page.get_by_label("Experimental stem").fill("An unrelated question")
        click("Run validation")
        expect(page.get_by_text("New wording needs", exact=False).first).to_be_visible()
        nav("Generation studio")
        click("Plan a local batch")
        click("Hard 48")
        with page.expect_download() as export:
            click("Download batch settings (JSON)")
        assert sum(json.loads(export.value.path().read_text())["grid"]) == 48
        assert not errors, errors
        print(
            "Verified tab isolation, withdrawal, practice, ambiguity, invalid edits and local planning"
        )
        browser.close()


if __name__ == "__main__":
    exercise(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8766/")
