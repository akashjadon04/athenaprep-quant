"""Check multi-item printing in a built local hosted studio, without modifying its bank."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8766/"
def exercise(browser, count, width):
    ctx = browser.new_context(viewport={"width": width, "height": 920})
    rows = json.loads(Path("docs/studio-data/items.json").read_text())
    approved = [r for r in rows if r["status"] == "review" and not r["checks"]["flags"]
                and r.get("steps") and len(r["options"]) == 4][:28]
    assert len(approved) >= 24
    # A simulated already-reviewed bank, kept strictly in this test tab. A
    # separate E2E check drives the real generate/solve/approve review path.
    fixture = dict(changes={r["id"]: {**r, "status":"approved"} for r in approved},
                   newDrafts={}, releases=[])
    ctx.add_init_script("if (!sessionStorage.getItem('athenaprep:review:v1')) sessionStorage.setItem('athenaprep:review:v1'," + json.dumps(json.dumps(fixture)) + ");")
    page=ctx.new_page()
    page.goto(BASE+"#releases")
    page.get_by_role("heading",name="Paper builder").wait_for()
    if count in (10,20,24):
        page.get_by_role("radio",name=str(count),exact=True).check()
    else:
        page.get_by_role("radio",name="Custom").check()
        page.get_by_role("spinbutton",name="Custom question count").fill(str(count))
    submit=page.get_by_role("button",name=f"Create {count}-question paper")
    expect(submit).to_be_enabled()
    if count==10:
        sample=page.get_by_role("link",name="Example question paper")
        for name in ('question-paper','answer-booklet'):
            for suffix in ('html','pdf'):
                response=ctx.request.get(f"{BASE}sample-{name}.{suffix}")
                assert response.ok, response.status
                if suffix=='pdf': assert response.body().startswith(b"%PDF-")
        page.get_by_text("Choose individual questions",exact=True).click()
        chooser=page.get_by_role("combobox",name="Topic",exact=True)
        chooser.select_option("Motion")
        expect(page.get_by_role("checkbox").first).to_be_visible()
        chooser.select_option("")
        first=page.get_by_role("list",name="Question order").get_by_role("listitem").first.inner_text()
        page.get_by_role("list",name="Question order").get_by_role("listitem").first.get_by_role("button",name=re.compile("down")).click()
        assert page.get_by_role("list",name="Question order").get_by_role("listitem").first.inner_text()!=first
    submit.click()
    expect(page.get_by_text("Paper ready in release history",exact=True)).to_be_visible()
    for kind in ("question paper","answer booklet"):
        with page.expect_popup() as event:
            page.get_by_role("button",name=f"Open {kind}",exact=True).click()
        popup=event.value
        expect(popup.get_by_role("heading",level=1,name=re.compile(kind,re.I))).to_be_visible()
        expect(popup.get_by_role("button",name="Print / save PDF")).to_be_visible()
        selector=".question" if kind=="question paper" else ".answer"
        assert popup.locator(selector).count()==count
        if kind=="question paper": assert popup.locator(".result,.steps,.keycell").count()==0
        else: assert popup.locator(".result").count()==count and popup.locator(".keycell").count()==count
        # Print the same document as the on-screen preview, then verify marked questions.
        filepath=f"/tmp/ath-builder-{count}-{kind.replace(' ','-')}.pdf"
        popup.pdf(path=filepath,prefer_css_page_size=True,print_background=True)
        output=subprocess.check_output(["pdftotext","-layout",filepath,"-"],text=True)
        assert "ATHENAPREP" in output
        assert not (kind=="question paper" and "QUICK ANSWER KEY" in output.upper())
        popup.close()
    page.get_by_text("Direct PDF and JSON downloads",exact=True).click()
    with page.expect_download() as event:
        page.get_by_role("button",name="student JSON",exact=True).click()
    data=json.loads(event.value.path().read_text())
    assert len(data)==count and all(set(r)=={"id","stem","options","unit"} for r in data)
    if count==10: assert data[0]["id"]==sorted([r["id"] for r in approved])[1]
    print(f"PASS {count} questions: approved selection, both HTML previews/printed PDFs, student JSON",flush=True)
    ctx.close()

if __name__=="__main__":
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("ATHENA_TEST_CHROMIUM"))
        with browser.new_context() as c:
            page=c.new_page()
            page.goto(BASE+"#releases")
            expect(page.get_by_role("button",name="Create 10-question paper")).to_be_disabled()
            expect(page.get_by_text(re.compile("Approve 10 more"))).to_be_visible()
            print("PASS insufficient approved questions disables creation",flush=True)
        for count,width in [(10,1440),(20,1280),(7,1024),(24,900)]:
            exercise(browser,count,width)
        browser.close()
