"""Exercise the generated HTML offline. Requires Playwright and a local Chrome binary."""
import json
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

PAGE = Path(__file__).resolve().parents[1] / "artifacts/loop-lab.html"


def validate(page, width):
    page.set_viewport_size({"width": width, "height": 820})
    page.goto(PAGE.as_uri())
    labs = json.loads(page.locator("#data").text_content())
    assert len(labs) == page.locator("nav button").count() > 0
    for i, lab in enumerate(labs):
        page.locator("nav button").nth(i).click()
        page.wait_for_function("title=>document.querySelector('h1').textContent===title", arg=lab["title"])
        page.click("#compare")
        assert page.locator("#question").is_hidden()
        assert page.locator("#pair section").count() == 2
        assert page.locator("#pair mark").count() == 2, lab["id"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), lab["id"]
        page.locator("#pair button").last.click()
        page.wait_for_function("id=>location.hash.endsWith('/'+id)", arg=lab["contrast"]["ids"][1])
        page.wait_for_selector("#playback")
        for j, case in enumerate(lab["cases"]):
            page.select_option("#cases", str(j))
            page.wait_for_function("q=>document.querySelector('#question').textContent===q", arg=case["question"])
            assert page.locator("#events li").count() == 1
            single = len(case["events"]) == 1
            if single:
                assert page.locator("#end").is_disabled()
                assert page.locator("#next").is_disabled()
            else:
                page.click("#end")
            assert page.locator("#answer").is_visible()
            assert page.locator("#result").text_content() == case["result"]
            assert page.locator("#events li code").all_text_contents() == [e["kind"] for e in case["events"]]
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), case["id"]
            if single:
                page.keyboard.press("ArrowRight")
                assert page.locator("#events li").count() == 1
                continue
            page.click("#next")
            assert page.locator("#events li").count() == 1
            page.keyboard.press("ArrowRight")
            assert page.locator("#events li").count() == 2
            page.keyboard.press("ArrowLeft")
            assert page.locator("#events li").count() == 1
    print(f"PASS: {width}px, {len(labs)} contrasts and {sum(len(l['cases']) for l in labs)} replays")


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=sys.argv[1]) if len(sys.argv) == 2 else pw.chromium.launch(channel="chrome")
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        for width in (1370, 375):
            validate(page, width)
        browser.close()
        if errors:
            raise RuntimeError(errors)


if __name__ == "__main__":
    main()
