"""Manual-audit companion: checks the actual Dash UI in an isolated Chromium session."""
import argparse, os, json, re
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
    expect(page.locator("#clip-count")).to_contain_text("videos tagged")

    def choose(box, option):
        scope = page.locator("#" + box)
        scope.locator(".Select-control").click()
        search = scope.locator("input")
        search.fill(option)
        scope.locator(".VirtualizedSelectOption").filter(has_text=re.compile(re.escape(option), re.I)).first.click()

    if not args.sample:
        expect(page.locator("#clip-count")).to_contain_text("1,095 of 1,153")
        expect(page.locator("#contrast")).to_contain_text("5,209 of 14,481")
    else:
        expect(page.locator("#clip-rows tbody tr").first).to_be_visible()
    before = page.locator("#clip-rows tbody tr").first.inner_text()
    if not args.sample:
        choose("page", "2")
        expect(page.locator("#clip-rows tbody tr").first).not_to_have_text(before)
    # The findings box loads the exceptions: tool use without feeding, and the CSV holds the whole list.
    page.get_by_role("button", name="List them").click()
    expect(page.locator("#list-mode input[value=first_only]")).to_be_checked()
    expect(page.locator("#clip-rows tbody tr").first).to_be_visible()
    with page.expect_download() as d:
        page.locator("#clip-csv").click()
    exceptions = Path(d.value.path()).read_text().strip().splitlines()[1:]
    if not args.sample:
        assert len(exceptions) == 58, len(exceptions)
    page.locator("#list-mode input[value=both]").check()
    page.locator("#quality input").check()
    if not args.sample:
        expect(page.locator("#clip-count")).to_contain_text("1,091 of 1,149")
    # Clicking a heatmap square must load that pair into both menus.
    # The top-left square pairs a behavior with itself, so click the second square of the first row.
    grid_area = page.locator("#pair-map .nsewdrag").first
    box = grid_area.bounding_box()
    n = page.locator("#pair-map .ytick").count()
    grid_area.click(position={"x": 1.5 * box["width"] / n, "y": 0.5 * box["height"] / n})
    row = page.locator("#pair-map .ytick text").last.text_content()  # y ticks are listed bottom to top
    column = page.locator("#pair-map .xtick text").nth(1).text_content()
    expect(page.locator("#tag-a .Select-value-label")).to_have_text(row)
    expect(page.locator("#tag-b .Select-value-label")).to_have_text(column)
    if args.screens:
        args.screens.mkdir(exist_ok=True, parents=True)
        page.screenshot(path=args.screens / "clip-dashboard.png", full_page=True)
    page.get_by_text("Animals, frame by frame", exact=True).click()
    expect(page.locator("#frame-count")).to_contain_text("483" if args.sample else "251,409")
    expect(page.locator("#frame-detail")).to_contain_text("checked with GBIF")
    choose("src", "panaf500")
    choose("animal", "gorilla")
    expect(page.locator("#frame-detail")).to_contain_text("Gorilla (genus)")
    # Menus list only what the chosen dataset contains: switching away from MammAlps drops red deer.
    choose("src", "mammalps")
    choose("animal", "red deer")
    expect(page.locator("#animal .Select-value-label")).to_have_text("red deer")
    choose("src", "panaf500")
    expect(page.locator("#animal .Select-value-label")).to_have_text("All animals")
    if not args.sample:
        # A PanAf500 clip names its byte-identical PanAf20K copy: one of the tool-use exceptions.
        choose("action", "Any action")
        choose("video", "Jje56HoTu7")
        expect(page.locator("#frame-detail")).to_contain_text("Same MP4 as PanAf20K video acp0005a9x")
    choose("src", "Both datasets")
    expect(page.locator("#frame-detail")).to_contain_text("checked with GBIF")
    if args.screens:
        page.screenshot(path=args.screens / "frame-dashboard.png", full_page=True)
    page.get_by_text("Where the data comes from", exact=True).click()
    expect(page.get_by_text("What each source can tell you")).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_text("Behaviors seen together", exact=True).click()
    expect(page.locator("#clip-count")).to_contain_text("videos tagged")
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
                "heatmap_click": True,
                "exceptions_csv_rows": len(exceptions),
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
