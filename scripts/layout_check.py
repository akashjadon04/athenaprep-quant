"""Read-only Chromium sweep. Exercise every workspace with motion disabled."""

from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect
from scripts.browser_check import serve

PAGES = {
    "Overview": ".liveCharts",
    "Generation studio": ".mix-preview, .skill-band",
    "Review desk": ".beginReview",
    "Question bank": ".facets",
    "Evaluation lab": ".evidence-nav",
    "Releases": ".dispatch",
    "Practice room": ".session-art",
    "Validation bench": ".flight",
}


def sweep(url, folder=None):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        errors = []
        for width, height in ((1440, 960), (820, 1024), (390, 844), (360, 780)):
            t = browser.new_page(
                viewport={"width": width, "height": height},
                has_touch=width <= 820,
                reduced_motion="reduce",
            )
            t.on("pageerror", lambda e: errors.append(str(e)))
            t.on(
                "response",
                lambda r: (
                    errors.append(f"{r.status} {r.url}") if r.status >= 400 else None
                ),
            )
            t.goto(url)
            t.set_default_timeout(15000)
            for theme in ("sunset", "night"):
                if theme == "night":
                    t.get_by_label("Night theme", exact=True).click()
                for n, (label, marker) in enumerate(PAGES.items()):
                    if (t.locator("aside").bounding_box() or {"x": -1})["x"] < 0:
                        t.get_by_label("Toggle sidebar").click()
                    t.locator(".nav button").filter(has_text=label).click()
                    expect(t.locator(marker).first).to_be_visible()
                    t.evaluate("document.fonts.ready")

                    def layout():
                        if not t.evaluate(
                            "document.documentElement.scrollWidth <= window.innerWidth"
                        ):
                            errors.append(f"{theme} {width} {label} overflow")

                    layout()
                    if folder and width != 360:
                        t.screenshot(path=Path(folder) / f"{theme}-{width}-{n}.png")
                    if label == "Validation bench":
                        slider = t.get_by_label("Journey clock")
                        slider.focus()
                        t.keyboard.press("Home")
                        expect(slider).to_have_attribute("aria-valuetext", "0 minutes")
                        t.keyboard.press("End")
                        expect(t.locator(".journey").first).to_contain_text("Arrived")
                    if label == "Evaluation lab":
                        for section in (
                            "CAT papers",
                            "Final blind set",
                            "Development",
                            "Hard batch",
                        ):
                            t.get_by_role("button", name=section, exact=True).click()
                            if t.locator(".evidence details").count():
                                t.locator(".evidence summary").first.click()
                            layout()
            print(width, "checked all 8 pages in both themes", flush=True)
            t.close()
        browser.close()
        assert not errors, errors
        print(
            "64 page and theme combinations passed without HTTP errors, page exceptions or horizontal overflow"
        )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sweep(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        with serve() as url:
            sweep(url)
