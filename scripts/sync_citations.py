"""Copy the citation lines, without the review notes, into README.md."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- BEGIN CITATIONS -->"
END = "<!-- END CITATIONS -->"
GROUPS = {
    "H": "History, geography and power",
    "I": "AI, information and inequality",
    "A": "Aid, health and public authority",
    "G": "Data, maps and human rights",
    "R": "Software, artwork and design",
}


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
    path = ROOT / "README.md"
    current = path.read_text(encoding="utf-8")
    updated = synchronize(current, (ROOT / "REFERENCES.md").read_text(encoding="utf-8"))
    if current != updated:
        path.write_text(updated, encoding="utf-8")
