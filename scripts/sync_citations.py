"""Synchronize collection credits, reading paths and the README bibliography."""
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN CITATIONS -->"
END = "<!-- END CITATIONS -->"
GROUPS = {
    "H": "History, geography and power",
    "T": "Works by the six figures in the portrait",
    "I": "AI, information and inequality",
    "A": "Aid, health and public authority",
    "G": "Data, maps and human rights",
    "R": "Software, artwork and design",
    "M": "CC0 images and videos",
    "P": "Places, archives and political geography",
    "D": "Digital systems, data and work",
    "E": "Aid, conflict and service delivery",
    "B": "Health systems and public power",
}


def collections():
    root = ROOT / "assets" / "media"
    for name in ("history", "modern", "clips"):
        yield from json.loads((root / f"{name}.json").read_text(encoding="utf-8"))


def credit_media(references):
    start, end = "<!-- BEGIN MEDIA -->", "<!-- END MEDIA -->"
    intro, rest = references.split(start)
    _, tail = rest.split(end)
    lines = []
    # Keep published links stable when another image joins an earlier collection.
    for item in sorted(collections(), key=lambda x: x["key"]):
        key = item["key"]
        if not re.fullmatch(r"M\d\d", key):
            raise ValueError(f"Invalid media reference {key}")
        kind = "video" if item["file"].endswith(".webm") else "image"
        lines.append(f'- <a id="{key}"></a>**[{key}]** {item["creator"]}. '
                     f'[{item["title"]}]({item["source"]}) [{kind}]. '
                     f'[CC0 rights record]({item["rights"]}) · '
                     f'[Atlas copy](assets/media/{item["file"]}).')
    return intro + start + "\n\n" + "\n".join(lines) + "\n\n" + end + tail


def reading_paths():
    path = ROOT / "content" / "reading-paths.json"
    return json.loads(path.read_text(encoding="utf-8"))


def cite_readings(references):
    start, end = "<!-- BEGIN READINGS -->", "<!-- END READINGS -->"
    intro, rest = references.split(start)
    _, tail = rest.split(end)
    groups = {}
    for key, reading in reading_paths().items():
        parent = reading["parent"]
        title = escape(reading["citation"], quote=False)
        note = escape(reading["reason"], quote=False)
        location = escape(reading["locator"], quote=False).rstrip(".")
        groups.setdefault(key[0], []).append(
            f'- <a id="{key}"></a>**[{key}]** {title} [Source]({reading["url"]})<br>\n'
            f'  <span class="reading-note">From <a href="#{parent}">{parent}</a> · {location}. {note}</span>')
    blocks = [f"### {GROUPS[g]}\n\n" + "\n\n".join(lines) for g, lines in groups.items()]
    return intro + start + "\n\n" + "\n\n".join(blocks) + "\n\n" + end + tail


def synchronize(readme, references):
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(END) < readme.index(START):
        raise ValueError("Expected one citation block in README.md")
    entries = re.findall(r'^- <a id="([A-Z]\d\d)"></a>\*\*\[\1\]\*\* (.+)$', references, re.M)
    keys = [key for key, _ in entries]
    if not keys or len(keys) != len(set(keys)) or keys != re.findall(r'<a id="([A-Z]\d\d)">', references):
        raise ValueError("Each reference needs a unique anchor and matching citation on one line")
    groups = {letter: [] for letter in GROUPS}
    for key, text in entries:
        groups[key[0]].append(f"- [**{key}**](REFERENCES.md#{key}) {text.removesuffix('<br>')}")
    blocks = []
    for letter, title in GROUPS.items():
        lines = groups[letter]
        blocks.append(f"<details>\n<summary>{title} ({len(lines)})</summary>\n\n"
                      + "\n".join(lines) + "\n\n</details>")
    return "\n\n".join([readme.split(START)[0] + START, *blocks, END + readme.split(END)[1]])


if __name__ == "__main__":
    refs = ROOT / "REFERENCES.md"
    original = refs.read_text(encoding="utf-8")
    revised = cite_readings(credit_media(original))
    if original != revised:
        refs.write_text(revised, encoding="utf-8")
    path = ROOT / "README.md"
    current = path.read_text(encoding="utf-8")
    updated = synchronize(current, revised)
    if current != updated:
        path.write_text(updated, encoding="utf-8")
