"""Exercise the built StoryMap with Playwright Chromium. Add --live to check Pages."""
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread

from playwright.sync_api import sync_playwright

from check import PUBLIC_SITE, ROOT, SITE


class LocalSite(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            # Browsers may cancel outstanding video range requests when leaving a tab.
            pass


def check_legend(page, root):
    page.goto(root + "storymap/relief.html#classify")
    page.locator("#classify[open] #below").wait_for()
    page.locator("#prisms .column").nth(11).wait_for()
    geometry = page.locator("#prisms polygon")
    shapes = "items => items.map(face => face.getAttribute('points'))"
    original = geometry.evaluate_all(shapes)
    for cutoff, expected in [(65, {"moz", "nga"}), (70, {"moz", "nga", "zaf", "tgo"}),
                             (75, {"moz", "nga", "zaf", "tgo", "ind", "egy"})]:
        button = page.get_by_role("button", name=f"{cutoff} years", exact=True)
        button.click()
        assert button.get_attribute("aria-pressed") == "true"
        assert page.locator("#below").inner_text() == f"{len(expected)} below {cutoff}"
        for area in ("#prisms", "#list"):
            ids = page.locator(area + " .below").evaluate_all("els => els.map(e => e.dataset.country)")
            assert set(ids) == expected
        assert geometry.evaluate_all(shapes) == original
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#slider").press("Home")
    assert "1800 · 12 of 12" in page.locator("#group-names").inner_text()
    page.locator("#slider").press("End")
    assert "2019 · 6 of 12" in page.locator("#group-names").inner_text()
    page.locator("#classify summary").click()
    assert page.locator("#classify[open]").count() == 0


def run(page, root):
    url = root + "storymap/"
    stops = json.loads((ROOT / "content/stops.json").read_text(encoding="utf-8"))
    evidence = json.loads((ROOT / "storymap/evidence.json").read_text(encoding="utf-8"))
    readings = json.loads((ROOT / "content/reading-paths.json").read_text(encoding="utf-8"))
    problems = []
    page.on("pageerror", lambda exc: problems.append(str(exc)))
    page.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.set_default_timeout(30000)
    page.goto(url + "#tour=Aid&stop=onset&tab=data")
    page.locator('#data a[download="onset.csv"]').wait_for()
    assert page.get_by_role("tab").all_inner_texts() == ["Maps", "Data", "Video", "Images", "References"]
    data = page.locator("#tab-data")
    data.focus()
    data.press("ArrowRight")
    page.locator("#video video").first.wait_for()
    page.locator("#tab-video").press("End")
    page.locator("#references .citation a").first.wait_for()
    page.locator("#tab-references").press("Home")
    page.locator("#maps canvas").wait_for()
    page.locator("#flat").click()
    page.locator('#flat[aria-pressed="true"]').wait_for()
    data.click()
    page.locator("#next").click()
    page.locator('#data a[download="food.csv"]').wait_for()
    assert "tab=data" in page.url and "view=map" in page.url
    with page.expect_download() as result:
        page.locator('#data a[download="food.csv"]').click()
    with result.value.path().open(encoding="utf-8-sig", newline="") as f:
        assert [row["stop"] for row in csv.DictReader(f)] == ["food"] * 4

    for index, stop in enumerate(stops):
        key = stop["id"]
        page.goto(url + "#stop=" + key)
        page.locator("#maps canvas").wait_for()
        assert page.locator("#title").inner_text() == stop["title"], key
        assert page.locator("#place").inner_text() == stop["place"], key
        reading = stop["reading"]
        assert page.locator("#context").inner_text() == f"{stop['context']} [{reading}]", key
        assert page.locator("#context a").get_attribute("href") == "../REFERENCES.html#" + reading, key
        assert page.locator("#sources .featured").inner_text() == reading, key
        assert page.locator("#title").evaluate("el => parseFloat(getComputedStyle(el).fontSize) <= 35"), key
        assert page.locator("#story, #context").evaluate_all(
            "els => els.every(el => {const px=parseFloat(getComputedStyle(el).fontSize); return px>=15 && px<17})"
        ), key
        data.click()
        page.locator(f'#data a[download="{key}.csv"]').wait_for()
        assert page.locator("#data dd").count() == 3
        if key in ("georgia", "rosling"):
            assert page.locator('#data a[href="relief.html#classify"]').is_visible(), key
        if key == "dhaka-measles":
            result = page.locator("#data output")
            assert "102%" in result.inner_text()
            slider = page.get_by_label("Campaign target in millions of children")
            for _ in range(4):
                slider.press("ArrowRight")
            assert "20 million · 92%" in result.inner_text()
            page.get_by_role("button", name="Restore UN target").click()
            assert "102%" in result.inner_text()
        page.locator("#tab-references").click()
        page.locator("#references .citation div a").first.wait_for()
        assert page.locator(".citation > a").all_text_contents() == stop["refs"]
        if "review" in stop:
            essay = page.locator(f'#references a[href="../REFERENCES.html#{stop["review"]}"]')
            assert essay.is_visible() and "Read the review" in essay.inner_text(), key
        assert page.locator(".citation div").evaluate_all("els => els.every(x=>x.querySelector('a'))"), key
        assert page.locator(".citation .reading-note").count() == sum(r in readings for r in stop["refs"]), key
        parent = page.locator(".selected-reading .reading-note a")
        assert parent.is_visible() and parent.get_attribute("href") == "../REFERENCES.html#" + readings[reading]["parent"], key
        page.locator("#tab-images").click()
        page.locator(f'#images img[src$="/atlas/{key}.png"]').wait_for(state="attached")
        imgs = page.locator("#images img")
        assert imgs.count() >= 2, key
        photo = evidence[key].get("photo")
        if photo:
            essay = page.locator("#images .photo-essay")
            assert photo["credit"] in essay.inner_text(), key
            assert essay.get_by_text("View the original report").get_attribute("href") == photo["url"]
            assert essay.get_by_text("2026 photo essay").get_attribute("href") == (
                "https://www.thinkglobalhealth.org/article/best-of-2026-a-year-of-global-health-in-photo")
            assert essay.locator(f'a[href="../REFERENCES.html#{photo["key"]}"]').is_visible()
        for i, img in enumerate(imgs.all()):
            page.locator("#images .item-nav button").nth(i).click()
            img.wait_for()
            img.evaluate("img => img.decode()")
        page.locator("#tab-video").click()
        page.locator(f'#video video[src$="/{key}.webm"]').wait_for()
        assert page.locator("#video details").count() == 1
        recording = evidence[key].get("recording")
        if recording:
            link = page.get_by_role("link", name=recording["title"] + " on YouTube")
            assert link.get_attribute("href") == recording["url"], key
            assert page.locator(f'#video a[href="../REFERENCES.html#{recording["key"]}"]').is_visible(), key
        for i, v in enumerate(page.locator("#video video").all()):
            if i:
                page.locator("#video .item-nav button").nth(i).click()
            v.wait_for()
            v.evaluate("v => { v.muted=true; return v.play(); }")
            page.wait_for_function("el => el.currentTime>0 && el.videoWidth>0", arg=v.element_handle())
            v.evaluate("v => v.pause()")
        if index % 10 == 0:
            print("Checked", index + 1, key, flush=True)
    page.set_viewport_size({"width": 360, "height": 780})
    for btn in page.get_by_role("tab").all():
        btn.click()
        page.wait_for_function("() => !document.querySelector('[role=tabpanel]:not([hidden])').innerText.includes('Opening resources')")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    check_legend(page, root)
    assert not problems, problems
    print(f"All five tabs passed for {len(stops)} stops on {root}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    server = None
    root = PUBLIC_SITE
    if not args.live:
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(LocalSite, directory=str(SITE)))
        Thread(target=server.serve_forever, daemon=True).start()
        root = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            run(browser.new_page(), root)
            browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()
