"""Check the local site after a build, without contacting any upstream service."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit

if __package__:
    from .sync_citations import synchronize
else:
    from sync_citations import synchronize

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


def check():
    refs = (ROOT / "REFERENCES.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert readme == synchronize(readme, refs), "Run python scripts/sync_citations.py before building"
    keys = re.findall(r'<a id="([A-Z]\d\d)">', refs)
    assert len(keys) == len(set(keys)) and keys
    assert set(keys) <= Page(SITE / "REFERENCES.html").ids
    assert {f"REFERENCES.html#{key}" for key in keys} <= set(Page(SITE / "README.html").links)
    records = json.loads((ROOT / "content/stops.json").read_text(encoding="utf-8"))
    assert len({s["id"] for s in records}) == len(records)
    assert records == sorted(records, key=lambda s: s["year"])
    for stop in records:
        assert stop["refs"] and set(stop["refs"]) <= set(keys), stop["id"]
        assert -90 <= stop["lat"] <= 90 and -180 <= stop["lon"] <= 180
        assert (stop["year"] > 2026) == (stop["theme"] == "Futures") == (stop["type"] == "Scenario")

    for path in (ROOT / "content").glob("*.*"):
        assert (SITE / "lite/files" / path.name).read_bytes() == path.read_bytes(), path
        if path.suffix == ".ipynb":
            chapter = SITE / "book" / path.with_suffix(".html").name
            assert f"../lite/lab/index.html?path={path.name}" in Page(chapter).links
            sources = re.findall(r"\b[HAIGR]\d\d\b", path.read_text(encoding="utf-8"))
            assert set(sources) <= set(keys), path
    assert (SITE / "lite/files/REFERENCES.md").read_text(encoding="utf-8") == refs

    tours = {s["theme"] for s in records} | {"All"}
    for path in [SITE / "README.html", SITE / "REFERENCES.html", *SITE.glob("storymap/*.html")]:
        for href in Page(path).links:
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
                assert params.keys() <= {"tour", "stop", "view"}, href
                assert params.get("view", "globe") in {"map", "globe"}, href
                tour = params.get("tour", "All")
                assert tour in tours, href
                if "stop" in params:
                    assert any(s["id"] == params["stop"] and
                               (tour == "All" or s["theme"] == tour) for s in records), href
            elif url.fragment:
                assert url.fragment in Page(target).ids, (path, href)
    print(f"Checked {len(keys)} reference keys, {len(records)} stops, lab inputs and local links.")


if __name__ == "__main__":
    check()
