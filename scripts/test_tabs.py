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


def check_introduction(page, url, stops):
    intro, first = stops[:2]
    page.goto(url)
    pins = page.locator("#examples a")
    pins.first.wait_for()
    assert page.locator("#count").text_content() == f"Stop 1 of {sum(s['theme'] != 'Futures' for s in stops)}"
    assert page.locator("#timeline [aria-current]").inner_text() == "Introduction"
    assert page.locator("#title").inner_text() == intro["title"]
    assert page.locator("#overview-reading").get_attribute("href") == "../REFERENCES.html#" + intro["review"]
    assert page.locator("#back").is_disabled()
    assert pins.count() == 3
    banner = page.locator("#portrait img")
    banner.wait_for()
    banner.evaluate("el => el.decode()")
    assert banner.get_attribute("src") == "../assets/atlas-of-power-portraits-labeled.png"
    assert page.locator("#portrait .banner").get_attribute("href") == banner.get_attribute("src")
    assert page.locator("#portrait-prompt").inner_text() == intro["portrait"]["prompt"]
    for i, person in enumerate(intro["portrait"]["thinkers"]):
        item = page.locator("#thinkers li").nth(i)
        assert person["name"] in item.text_content() and person["question"] in item.inner_text()
        item.get_by_text(person["concept"], exact=True).click()
        banner.wait_for(state="hidden")
        assert page.locator("#title").inner_text() == next(s["title"] for s in stops if s["id"] == person["stop"])
        page.go_back()
        banner.wait_for()
    page.locator("#next").click()
    page.locator("#examples a").first.wait_for(state="detached")
    assert not banner.is_visible()
    assert page.locator("#title").inner_text() == first["title"]
    page.locator("#back").click()
    pins.first.wait_for()
    assert "stop=intro" in page.url
    page.reload()
    pins.first.wait_for()
    original = page.viewport_size
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.locator("#thinkers span").all_inner_texts() == [p["name"] for p in intro["portrait"]["thinkers"]]
    assert banner.bounding_box()["width"] <= 360
    for view in ("globe", "flat"):
        page.locator("#" + view).click()
        page.locator(f'#{view}[aria-pressed="true"]').wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for i, key in enumerate(intro["examples"]):
            assert pins.nth(i).is_visible() and "stop=" + key in pins.nth(i).get_attribute("href")
    pins.last.click()
    assert "stop=" + intro["examples"][-1] in page.url and "view=map" in page.url
    page.locator("#examples a").first.wait_for(state="detached")
    assert page.locator("#title").evaluate("e => e.getBoundingClientRect().top >= 0")
    page.set_viewport_size(original)
    for tour in ("Space", "Aid", "AI", "Futures"):
        page.goto(url + "#tour=" + tour)
        page.locator("#back:disabled").wait_for()
        assert page.locator("#title").inner_text() == next(s["title"] for s in stops if s["theme"] == tour)


def check_withdrawal(page, url, stops):
    tour = json.loads((ROOT / "content/withdrawal.json").read_text(encoding="utf-8"))
    route = [(i, step) for i, chapter in enumerate(tour["chapters"]) for step in chapter["stops"]]
    records = {s["id"]: s for s in stops}

    def wait_for_stop(key):
        page.locator(f'#data a[download="{key}.csv"]').wait_for()
        assert page.locator("#title").inner_text() == records[key]["title"], key
        assert all(param in page.url for param in ("tour=Withdrawal", "view=map", "tab=data")), key

    page.goto(url + "../CITATION_AUDIT.html")
    page.locator('a[href$="#tour=Withdrawal"]').click()
    guide = page.locator("#tour-guide")
    guide.wait_for()
    assert page.url == url + "#tour=Withdrawal"
    page.locator("#flat").click()
    page.locator('#flat[aria-pressed="true"]').wait_for()
    page.locator("#tab-data").click()
    assert page.locator("#theme").input_value() == "Withdrawal"
    assert page.locator("#tour-title").text_content() == tour["title"]
    assert route[0][1]["id"] == "pause" and page.locator("#back").is_disabled()
    chapters = page.locator("#chapters button")
    assert chapters.count() == len(tour["chapters"])
    for index, (chapter, step) in enumerate(route):
        if index:
            page.locator("#next").click()
        key = step["id"]
        wait_for_stop(key)
        reading = records[key]["reading"]
        assert page.locator("#sources .featured").get_attribute("href") == "../REFERENCES.html#" + reading, key
        assert step["label"] in page.locator("#timeline [aria-current=step]").text_content(), key
        assert step["note"] in page.locator("#tour-note").text_content(), key
        assert chapters.nth(chapter).get_attribute("aria-current") == "step", key
        if "records" in step:
            tracker = tour["tracker"]
            assert page.locator(f'#data a[href="{tracker["doi"]}"]').is_visible()
            assert page.locator(f'#data a[href="{tracker["licenseUrl"]}"]').is_visible()
            with page.expect_download() as result:
                page.locator(f'#data a[download="{key}.csv"]').click()
            with result.value.path().open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            for record in step["records"]:
                assert page.locator(f'#tour-records a[href="{record["url"]}"]').is_visible()
                for row in rows:
                    credit = row["tracker_attribution"]
                    assert all(v in credit for v in (tracker["doi"], tracker["licenseUrl"],
                                                     record["id"], record["url"])), key
                    if "G11" in records[key]["refs"]:
                        assert "GeoNames" in row["coordinate_attribution"]
    assert page.locator("#next").is_disabled()
    page.locator("#back").click()
    wait_for_stop(route[-2][1]["id"])
    original = page.viewport_size
    page.set_viewport_size({"width": 360, "height": 780})
    for i, chapter in enumerate(tour["chapters"]):
        chapters.nth(i).click()
        first = chapter["stops"][0]["id"]
        wait_for_stop(first)
        assert "stop=" + first in page.url
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.reload()
    wait_for_stop(tour["chapters"][-1]["stops"][0]["id"])
    assert guide.is_visible() and page.locator("#flat").get_attribute("aria-pressed") == "true"
    page.locator("#theme").select_option("All")
    guide.wait_for(state="hidden")
    assert page.locator("#title").inner_text() == stops[0]["title"]
    page.set_viewport_size(original)


def run(page, root):
    url = root + "storymap/"
    stops = json.loads((ROOT / "content/stops.json").read_text(encoding="utf-8"))
    evidence = json.loads((ROOT / "storymap/evidence.json").read_text(encoding="utf-8"))
    readings = json.loads((ROOT / "content/reading-paths.json").read_text(encoding="utf-8"))
    problems = []
    page.on("pageerror", lambda exc: problems.append(str(exc)))
    page.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.set_default_timeout(30000)
    check_introduction(page, url, stops)
    check_withdrawal(page, url, stops)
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
        if key == "intro":
            assert "null" not in page.locator("#data").inner_text()
            with page.expect_download() as result:
                page.locator('#data a[download="intro.csv"]').click()
            with result.value.path().open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            assert len(rows) == 4 and all(r["latitude"] == r["longitude"] == "" for r in rows)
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
