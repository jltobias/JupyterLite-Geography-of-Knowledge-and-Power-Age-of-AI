"""Optional offline renderer for the checked-in illustrations and silent map videos.

Requires Playwright with Chromium, imageio-ffmpeg and Georgia/Arial fonts.
Run python scripts/render_media.py [stop ...] to rebuild one or more pairs.
"""
import argparse
from base64 import b64decode
import json
from pathlib import Path
import subprocess

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
OUT = ASSETS / "media" / "atlas"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def render(page, stop):
    stem = OUT / stop["id"]
    page.evaluate("stop => prepare(stop)", stop)
    stem.with_suffix(".png").write_bytes(b64decode(page.evaluate("plate()")))
    ffmpeg = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y",
              "-f", "image2pipe", "-framerate", "12", "-vcodec", "png", "-i", "-",
              "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuv420p", "-crf", "31",
              "-b:v", "0", "-threads", "4", "-row-mt", "1", "-deadline", "realtime",
              "-cpu-used", "5", "-g", "60", str(stem.with_suffix(".webm"))]
    with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as process:
        # Keep still frames long enough to read without rerasterizing them.
        for chapter in range(4):
            motion = 24 if chapter == 0 else 10
            frames = page.evaluate("([part, n]) => sequence(part, n)", [chapter, motion])
            for png in frames:
                encoded = b64decode(png)
                process.stdin.write(encoded)
            for _ in range(54 - motion):
                process.stdin.write(encoded)
        process.stdin.close()
        if process.wait():
            raise RuntimeError(f"Video encoding failed for {stem}")
    print(f"{stem.name} rendered", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    ids = parser.parse_args().ids
    stops = {s["id"]: s for s in read("content/stops.json")}
    evidence = read("storymap/evidence.json")
    tour = read("content/withdrawal.json")
    tracker = tour["tracker"]
    records = {s["id"]: s["records"] for chapter in tour["chapters"]
               for s in chapter["stops"] if "records" in s}
    if set(ids) - set(evidence):
        parser.error("Unknown stop ID")
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.add_script_tag(path=str(ROOT / "scripts" / "render_media.js"))
        page.evaluate("([icons, land]) => setup(icons, land)",
                      [read("scripts/maki-paths.json"), read("assets/ne_110m_land.geojson")])
        for stop in stops.values():
            if not ids or stop["id"] in ids:
                # The artwork credits the evidence rows. The narrative's additional
                # reading list stays in the interactive References tab.
                guide = evidence[stop["id"]]
                sources = guide.get("sources") or [k for k in stop["refs"] if k[0] in "HAIG"]
                examples = [stops[key] for key in stop.get("examples", [])]
                credit = ""
                if stop["id"] in records:
                    keys = " / ".join(r["id"] for r in records[stop["id"]])
                    credit = (f"Adapted from {tracker['creator']} · Impact Tracker v{tracker['version']} · "
                              f"{tracker['license']} · {tracker['doi']} · {keys}")
                    if "G11" in stop["refs"]:
                        credit += " · Map centre © GeoNames"
                render(page, {**stop, **guide, "refs": sources, "examples": examples, "credit": credit})
        browser.close()


if __name__ == "__main__":
    main()
