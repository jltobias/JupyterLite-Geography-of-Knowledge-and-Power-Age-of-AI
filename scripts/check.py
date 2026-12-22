"""Check the local site after a build, without contacting any upstream service."""
import argparse
import csv
from functools import cache
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit
from zipfile import ZipFile

if __package__:
    from .sync_citations import cite_readings, collections, credit_media, reading_paths, synchronize
else:
    from sync_citations import cite_readings, collections, credit_media, reading_paths, synchronize

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_build" / "site"
PUBLIC_SITE = "https://jltobias.github.io/JupyterLite-Geography-of-Knowledge-and-Power-Age-of-AI/"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = set()
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.add(values["id"])
        if tag in {"a", "img", "script", "link"}:
            self.links.append(values.get("src") or values.get("href", ""))


def check_resources(stops, refs):
    root = SITE / "assets/media"
    ids = {s["id"] for s in stops}
    guides = json.loads((SITE / "storymap/evidence.json").read_text(encoding="utf-8"))
    symbols = json.loads((ROOT / "scripts/maki-paths.json").read_text(encoding="utf-8"))
    assert set(guides) == ids
    for stop in stops:
        guide = guides[stop["id"]]
        assert set(guide.get("sources", [])) <= set(stop["refs"]), stop["id"]
        for kind in ("recording", "photo"):
            item = guide.get(kind)
            if not item:
                continue
            key = item["key"]
            assert key in stop["refs"], stop["id"]
            citation = refs.split(f'<a id="{key}"></a>', 1)[1].splitlines()[0]
            assert f']({item["url"]})' in citation, key
            if kind == "recording":
                assert f'[{item["title"]}]({item["url"]})' in citation, key
            else:
                assert "G09" in stop["refs"] and item["credit"].split(" · ")[0] in citation, key
    illustrated = set()
    credited = set()
    for item in collections():
        assert item["stops"] and set(item["stops"]) <= ids
        assert all(item[k].strip() for k in ("title", "alt", "creator", "caption"))
        assert all(item[k].startswith("https://") for k in ("source", "rights"))
        path = root / item["file"]
        assert path.is_file() and path.stat().st_size > 0, path
        credited.add(item["file"])
        if path.suffix in {".jpg", ".png"}:
            illustrated.update(item["stops"])
    assert illustrated == ids, ids - illustrated
    files = {p.relative_to(ROOT / "assets/media").as_posix()
             for p in (ROOT / "assets/media").glob("*/*") if p.is_file() and p.parent.name != "atlas"}
    assert files == credited, files ^ credited
    for key, guide in guides.items():
        assert guide["limit"] and len(guide["rows"]) == 3, key
        for row in guide["rows"]:
            assert row["label"] and row["value"] and row["icon"] in symbols, key
        for ext, magic in ((".png", b"\x89PNG"), (".webm", b"\x1aE\xdf\xa3")):
            with (root / "atlas" / (key + ext)).open("rb") as f:
                assert f.read(4) == magic, key


def check_tracker(archive, entries):
    """Match the curated links to the publisher's CSV without distributing the archive."""
    with ZipFile(archive) as bundle:
        raw = bundle.read("the-aid-report-impact-tracker-v1.0-2026-08-18.csv")
    assert sha256(raw).hexdigest() == "69e91c83076736eabf16fef45ce8cdceadbd23bdbb934c87b064ac5b3c71c6df"
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    original = {r["impact_id"]: r["impact_details_url"] for r in rows}
    assert len(original) == 1090
    for key, url in entries.items():
        assert original[key] == url, key
    print(f"Verified {len(entries)} tracker entries against the v1.0 archive.")


def check_withdrawal(records, refs, archive):
    path = ROOT / "content/withdrawal.json"
    tour = json.loads(path.read_text(encoding="utf-8"))
    assert (SITE / "content/withdrawal.json").read_bytes() == path.read_bytes()
    assert tour["title"] in refs and tour["intro"].strip()
    tracker = tour["tracker"]
    citation = refs.split('<a id="A50"></a>', 1)[1].splitlines()[0]
    for field in ("title", "creator", "version", "doi", "license", "licenseUrl"):
        assert tracker[field] in citation, field
    assert tracker["changes"].strip()
    stops = {s["id"]: s for s in records if s["theme"] == "Aid"}
    route, entries = set(), {}
    for chapter in tour["chapters"]:
        assert chapter["title"] and chapter["stops"]
        for step in chapter["stops"]:
            key = step["id"]
            assert key not in route and key in stops and step["note"] and step["label"], key
            route.add(key)
            if "link" in step:
                url = urlsplit(step["link"]["url"])
                target = SITE / "storymap" / url.path
                assert target.is_file(), key
                if url.fragment:
                    assert url.fragment in Page(target).ids, key
                if url.query:
                    assert (SITE / "lite/files" / dict(parse_qsl(url.query))["path"]).is_file()
            if "records" in step:
                assert "A50" in stops[key]["refs"], key
                for entry in step["records"]:
                    tag = entry["id"]
                    assert re.fullmatch(r"TAR-\d{4}", tag) and tag not in entries
                    assert entry["label"] and entry["url"].startswith("https://www.theaidreport.us/")
                    assert f'[{tag}]({entry["url"]})' in refs, tag
                    entries[tag] = entry["url"]
    assert set(entries) == set(re.findall(r"TAR-\d{4}", refs))
    assert len(entries) == 8
    if archive:
        check_tracker(archive, entries)
    return route


def check(archive=None):
    # Hundreds of fragment links share the same bibliography and chapter pages.
    page = cache(Page)
    refs = (ROOT / "REFERENCES.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert refs == credit_media(refs), "Run python scripts/sync_citations.py to refresh media credits"
    assert refs == cite_readings(refs), "Run python scripts/sync_citations.py to refresh readings"
    assert readme == synchronize(readme, refs), "Run python scripts/sync_citations.py before building"
    keys = re.findall(r'<a id="([A-Z]\d\d)">', refs)
    assert len(keys) == len(set(keys)) and keys
    assert set(keys) <= page(SITE / "REFERENCES.html").ids
    assert "six-thinkers-on-power-and-health" in page(SITE / "REFERENCES.html").ids
    assert {f"REFERENCES.html#{key}" for key in keys} <= set(page(SITE / "README.html").links)
    # JupyterLite lists some dependencies without extracting their notices.
    supplement = set((SITE / "assets/frontend-notices.txt").read_text(encoding="utf-8").splitlines())
    for folder in ("build", "extensions/@jupyterlite/pyodide-kernel-extension/static"):
        manifest = SITE / "lite" / folder / "third-party-licenses.json"
        packages = json.loads(manifest.read_text(encoding="utf-8"))["packages"]
        missing = {f'{p["name"]}@{p["versionInfo"]}' for p in packages if not p.get("extractedText")}
        assert missing <= supplement, ("Check frontend notices", missing - supplement)
    records = json.loads((ROOT / "content/stops.json").read_text(encoding="utf-8"))
    withdrawal = check_withdrawal(records, refs, archive)
    # Source keys can also appear in prose, embedded UI links and notebooks.
    for path in [*ROOT.glob("*.md"), *ROOT.glob("assets/*.md"),
                 *ROOT.glob("book/*.md"), *ROOT.glob("storymap/*.*"), *ROOT.glob("content/*.ipynb")]:
        cited = set(re.findall(r"\b[HTAIGRMPDEB]\d\d\b", path.read_text(encoding="utf-8")))
        assert cited <= set(keys), (path, cited - set(keys))
    primary = {k for k in keys if k.startswith("T")}
    assert len(primary) >= 12 and primary == {k for s in records for k in s["refs"] if k.startswith("T")}
    readings = reading_paths()
    with (ROOT / "content/source-review.csv").open(encoding="utf-8", newline="") as stream:
        audit = list(csv.DictReader(stream))
    original = {row["original_key"] for row in audit}
    assert len(original) == len(audit) == 184 and original <= set(keys)
    assert len(readings) >= len(original) and original.isdisjoint(readings)
    for row in audit:
        key = row["original_key"]
        assert row["review"].strip() and row["original_entry"] == f"{PUBLIC_SITE}REFERENCES.html#{key}", key
        assert set(row["retained_readings"].split()) == {k for k, v in readings.items() if v["parent"] == key}, key
    assert len(readings) == len({x["url"].lower() for x in readings.values()})
    assert set(readings) == {k for s in records for k in s["refs"] if k[0] in "PDEB"}
    for key, item in readings.items():
        assert item["parent"] in original, key
        assert all(item[x].strip() for x in ("locator", "reason", "citation")), key
        assert item["url"].startswith("https://"), key
    check_resources(records, refs)
    assert len({s["id"] for s in records}) == len(records)
    intro, *dated = records
    assert (intro["id"], intro["theme"], intro["type"]) == ("intro", "All", "Overview")
    assert all(intro[k] is None for k in ("year", "lat", "lon"))
    assert len(intro["examples"]) == len(set(intro["examples"])) == 3
    assert set(intro["examples"]) <= {s["id"] for s in dated if s["theme"] != "Futures"}
    thinkers = intro["portrait"]["thinkers"]
    assert len(thinkers) == len({p["stop"] for p in thinkers}) == 6
    assert {p["stop"] for p in thinkers} <= {s["id"] for s in dated if "review" in s}
    assert all(p["name"] in readme and p["concept"] and p["question"] for p in thinkers)
    assert "R15" in intro["refs"]
    banner = "assets/atlas-of-power-portraits-labeled.png"
    assert f"]({banner})" in readme and "../" + banner in page(SITE / "storymap/index.html").links
    assert dated == sorted(dated, key=lambda s: s["year"])
    for stop in records:
        if set(stop["refs"]) & primary:
            assert "review" in stop, stop["id"]
        if "review" in stop:
            assert stop["review"] in page(SITE / "REFERENCES.html").ids, stop["id"]
        assert stop["context"].strip() and stop["reading"] in readings, stop["id"]
        assert stop["reading"] in stop["refs"] and len(set(stop["refs"]) & readings.keys()) >= 2, stop["id"]
        assert len(set(stop["refs"])) == len(stop["refs"]), stop["id"]
        assert stop["refs"] and set(stop["refs"]) <= set(keys), stop["id"]
        if stop is intro:
            continue
        assert -90 <= stop["lat"] <= 90 and -180 <= stop["lon"] <= 180
        assert (stop["year"] > 2026) == (stop["theme"] == "Futures") == (stop["type"] == "Scenario")

    for path in (ROOT / "content").glob("*.*"):
        assert (SITE / "lite/files" / path.name).read_bytes() == path.read_bytes(), path
        if path.suffix == ".ipynb":
            chapter = SITE / "book" / path.with_suffix(".html").name
            assert f"../lite/lab/index.html?path={path.name}" in page(chapter).links
    assert (SITE / "lite/files/REFERENCES.md").read_text(encoding="utf-8") == refs
    assert (SITE / "lite/files/CITATION_AUDIT.md").read_bytes() == (ROOT / "CITATION_AUDIT.md").read_bytes()

    tours = {s["theme"] for s in records} | {"All", "Withdrawal"}
    for path in [SITE / "README.html", SITE / "REFERENCES.html", SITE / "CITATION_AUDIT.html",
                 *SITE.glob("storymap/*.html")]:
        for href in page(path).links:
            url = urlsplit(href.removeprefix(PUBLIC_SITE))
            if url.scheme or url.netloc:
                continue
            base = SITE if href.startswith(PUBLIC_SITE) else path.parent
            target = base / url.path if url.path else path
            if target.is_dir():
                target /= "index.html"
            assert target.is_file(), (path, href)
            if target.resolve() == SITE / "lite/lab/index.html" and url.query:
                notebook = dict(parse_qsl(url.query))["path"]
                assert (SITE / "lite/files" / notebook).is_file(), href
            if target.resolve() == SITE / "storymap/index.html" and url.fragment:
                params = dict(parse_qsl(url.fragment, strict_parsing=True, keep_blank_values=True))
                assert params.keys() <= {"tour", "stop", "view", "tab"}, href
                assert params.get("tab", "maps") in {"maps", "data", "images", "video", "references"}, href
                assert params.get("view", "globe") in {"map", "globe"}, href
                tour = params.get("tour", "All")
                assert tour in tours, href
                if "stop" in params and tour == "Withdrawal":
                    assert params["stop"] in withdrawal, href
                elif "stop" in params:
                    assert any(s["id"] == params["stop"] and
                               (tour == "All" or s["theme"] == tour) for s in records), href
            elif url.fragment:
                assert url.fragment in page(target).ids, (path, href)
    print(f"Checked {len(keys)} reference keys, {len(records)} stops, lab inputs and local links.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracker", type=Path, help="Optional local Impact Tracker v1.0 ZIP from A50")
    check(parser.parse_args().tracker)
