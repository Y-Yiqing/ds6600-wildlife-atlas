"""Manual-audit companion: checks the actual Dash UI in an isolated Chromium session."""
import argparse, os, json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

p = argparse.ArgumentParser()
p.add_argument("url")
p.add_argument("--sample", action="store_true")
p.add_argument("--screens", type=Path)
args = p.parse_args()
with sync_playwright() as pw:
    exe = os.environ.get("CHROME_BIN")
    browser = pw.chromium.launch(headless=True, **({"executable_path": exe} if exe else {}))
    page = browser.new_page(viewport={"width": 1220, "height": 970})
    page.set_default_timeout(90000)
    errors = []
    page.on("pageerror", lambda x: errors.append(str(x)))
    page.goto(args.url, wait_until="domcontentloaded", timeout=120000)
    expect(page.get_by_role("heading", name="Wildlife Behavior Atlas")).to_be_visible()
    expect(page.locator("#clip-count")).to_contain_text("clips tagged")

    def choose(box, option):
        scope = page.locator("#" + box)
        scope.locator(".Select-control").click()
        search = scope.locator("input")
        search.fill(option)
        search.press("Enter")

    if not args.sample:
        expect(page.locator("#clip-count")).to_contain_text("220 of 232")
        expect(page.locator("#contrast")).to_contain_text("1,048 of 2,911")
    else:
        expect(page.locator("#clip-rows tbody tr").first).to_be_visible()
    before = page.locator("#clip-rows tbody tr").first.inner_text()
    if not args.sample:
        choose("page", "2")
        expect(page.locator("#clip-rows tbody tr").first).not_to_have_text(before)
    page.locator("#quality input").check()
    if not args.sample:
        expect(page.locator("#clip-count")).to_contain_text("219 of 231")
    if args.screens:
        args.screens.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=args.screens / "clip-dashboard.png", full_page=True)
    page.get_by_text("Frame evidence", exact=True).click()
    expect(page.locator("#frame-count")).to_contain_text("483" if args.sample else "3,056")
    expect(page.locator("#frame-detail")).to_contain_text("Reviewed classification")
    choose("src", "panaf500")
    choose("animal", "gorilla")
    expect(page.locator("#frame-detail")).to_contain_text("Gorilla (genus)")
    choose("animal", "red deer")
    expect(page.locator("#frame-count")).to_contain_text("0 matching")
    expect(page.locator("#frame-detail")).to_contain_text("No matching video")
    choose("animal", "All animals")
    choose("src", "Both collections")
    expect(page.locator("#frame-detail")).to_contain_text("Reviewed classification")
    if args.screens:
        page.screenshot(path=args.screens / "frame-dashboard.png", full_page=True)
    page.get_by_text("Sources & quality", exact=True).click()
    expect(page.get_by_text("What each source can tell you")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Whole-video labels", exact=True).click()
    expect(page.locator("#clip-count")).to_contain_text("clips tagged")
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth + 2"
    ), "Mobile overflow"
    assert not errors, errors
    print(
        json.dumps(
            {
                "url": args.url,
                "clip_query": True,
                "quality_filter": True,
                "pagination": not args.sample,
                "frame_lookup": True,
                "absent_combination": True,
                "source_tab": True,
                "mobile_width": 390,
                "page_errors": errors,
            }
        )
    )
    browser.close()
