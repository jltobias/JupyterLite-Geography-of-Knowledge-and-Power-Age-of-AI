"""Build the static atlas, executed Jupyter Book and Pyodide Lab. Run from any directory."""
from importlib.metadata import distribution
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "_build"
SITE = WORK / "site"
NOTEBOOKS = ROOT / "content"
PUBLIC_SITE = "https://jltobias.github.io/JupyterLite-Geography-of-Knowledge-and-Power-Age-of-AI/"


def package_notices():
    """Publish the actual license files for the pinned tools and book components."""
    packages = [line.split("==")[0] for line in (ROOT / "requirements.txt").read_text().splitlines()
                if "==" in line]
    packages += ["sphinx", "myst-nb", "myst-parser", "pygments", "sphinx-book-theme",
                 "pydata-sphinx-theme", "sphinx-thebe", "sphinx-design", "sphinx-togglebutton",
                 "sphinx-copybutton", "sphinx-external-toc", "sphinx-comments"]
    notices = ["Atlas build tools and book components\nSee REFERENCES.html#software-artwork-and-design for browser assets."]
    for name in packages:
        dist = distribution(name)
        files = [f for f in dist.files if ".dist-info/" in str(f)
                 and f.name.upper().startswith(("LICENSE", "COPYING", "NOTICE"))]
        if not files:
            raise RuntimeError(f"Check license files for {name} {dist.version}")
        for file in files:
            notices.append(f"=== {name} {dist.version} / {file.name} ===\n\n{file.read_text(encoding='utf-8')}")
    (SITE / "THIRD_PARTY_NOTICES.txt").write_text("\n\n".join(notices), encoding="utf-8")


def chapter_links(book):
    """Add navigation to staged markdown only. The code in both editions stays identical."""
    stops = {"01-archive": "georgia", "02-clinic": "goa", "03-gaps": "rosling",
             "04-targeting": "novissi", "05-aid": "onset", "06-futures": "appeal"}
    for name, stop in stops.items():
        path = book / f"{name}.ipynb"
        chapter = json.loads(path.read_text(encoding="utf-8"))
        introduction = chapter["cells"][0]["source"]
        route = f"stop={stop}"
        exercise = ""
        if name == "05-aid":
            route = f"tour=Aid&amp;{route}"
            exercise = '<a href="../storymap/power.html">Try the aid allocation experiment</a> · '
        introduction.insert(2, (
            f'<a href="../lite/lab/index.html?path={path.name}">Run this notebook in the lab</a> · '
            f'<a href="../storymap/index.html#{route}">Find this case on the map</a> · '
            f'{exercise}<a href="../REFERENCES.html">Read the sources</a>\n\n'
        ))
        path.write_text(json.dumps(chapter, ensure_ascii=False), encoding="utf-8")


def page(name):
    """Render the trusted local Markdown documents with stable anchors."""
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    tokens = md.parse((ROOT / f"{name}.md").read_text(encoding="utf-8"))
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            slug = re.sub(r"[^\w -]", "", tokens[i+1].content.lower()).replace(" ", "-")
            token.attrSet("id", slug)
        for child in token.children or []:
            if child.type == "link_open":
                href = child.attrGet("href")
                if href.startswith(("README.md", "REFERENCES.md", "CITATION_AUDIT.md")):
                    child.attrSet("href", href.replace(".md", ".html", 1))
                elif href.startswith((PUBLIC_SITE, "http://127.0.0.1:8000/")):
                    # GitHub documents need absolute links. Each built edition
                    # should open its own tours, including a preview before publication.
                    child.attrSet("href", href.removeprefix(PUBLIC_SITE).removeprefix("http://127.0.0.1:8000/"))
                elif href.endswith(".ipynb") and href.startswith("content/"):
                    child.attrSet("href", "lite/lab/index.html?path=" + Path(href).name)
                elif href == "book/index.md":
                    child.attrSet("href", "book/index.html")
    html = md.renderer.render(tokens, md.options, {})
    doc = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name.replace('_', ' ').title()} · Geography of Knowledge and Power</title>
<style>
body{{max-width:54rem;padding:1.5rem;margin:auto;background:#f8f5ec;color:#122f40;
font:1.04rem/1.65 system-ui;overflow-wrap:anywhere}}
nav{{border-bottom:2px solid;padding-bottom:1rem}}a{{color:#086963;text-underline-offset:.2em}}
h1,h2,h3{{font-family:Georgia,serif;line-height:1.2}}h2{{margin-top:2em}}
img{{width:100%}}li{{margin:1em 0}}li:has(:target){{background:#ffedc8}}:target{{scroll-margin:3em}}
table{{border-collapse:collapse;font-size:.92rem}}td,th{{padding:.6rem;text-align:left;vertical-align:top;border:1px solid #b5c9c6}}
summary{{padding:.65rem 0;cursor:pointer;font-weight:650;color:#086963}}details{{border-top:1px solid #b5c9c6}}
pre{{padding:1rem;background:#fffdf7;overflow:auto}}code{{white-space:pre-wrap}}
</style>
<nav><a href="storymap/index.html">Atlas</a> · <a href="book/index.html">Book</a> ·
<a href="lite/lab/index.html">Python lab</a> · <a href="REFERENCES.html">Review</a> ·
<a href="README.html">Project</a></nav><main>{html}</main></html>"""
    (SITE / f"{name}.html").write_text(doc, encoding="utf-8")


def build():
    SITE.mkdir(parents=True, exist_ok=True)
    package_notices()
    for folder in ("storymap", "assets", "content", "scripts", "book"):
        shutil.copytree(ROOT / folder, SITE / folder, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", ".ipynb_checkpoints"))
    for name in ("README", "REFERENCES", "CITATION_AUDIT"):
        page(name)
    shutil.copy2(ROOT / "requirements.txt", SITE)
    (SITE / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><title>Atlas</title>'
        '<meta http-equiv="refresh" content="0; url=storymap/index.html">'
        '<a href="storymap/index.html">Open the storymap</a></html>', encoding="utf-8")
    (SITE / ".nojekyll").touch()

    # Stage the same sources for both tools, keeping generated files out of content/.
    lab = WORK / "lab-content"
    shutil.copytree(NOTEBOOKS, lab, dirs_exist_ok=True)
    shutil.copy2(ROOT / "REFERENCES.md", lab)
    shutil.copy2(ROOT / "CITATION_AUDIT.md", lab)
    # On Windows, --user installations can put the kernel outside sys.prefix.
    # Include just the requested kernel, without unrelated local extensions.
    ext = "@jupyterlite/pyodide-kernel-extension"
    kernel = next(p.locate().resolve().parent for p in distribution("jupyterlite-pyodide-kernel").files
                  if str(p).endswith(f"{ext}/package.json"))
    subprocess.run(["jupyter", "lite", "build", "--contents", str(lab), "--ignore-sys-prefix",
                    f"--LiteBuildConfig.federated_extensions={kernel}",
                    "--output-dir", str(SITE / "lite"), "--disable-addons", "jupyterlite-xeus"],
                   cwd=WORK, check=True)
    config = json.loads((SITE / "lite" / "jupyter-lite.json").read_text(encoding="utf-8"))
    if not any(item["name"] == ext for item in config["jupyter-config-data"]["federated_extensions"]):
        raise RuntimeError("The built lab is missing its Python kernel.")
    # Use a new Sphinx index on every build. Windows can lock an old searchindex.js.
    with TemporaryDirectory(dir=WORK, prefix="chapters-") as staging:
        book = Path(staging)
        shutil.copytree(ROOT / "book", book, dirs_exist_ok=True)
        shutil.copytree(NOTEBOOKS, book, dirs_exist_ok=True)
        chapter_links(book)
        shutil.copy2(ROOT / "assets" / "atlas-of-power.png", book)
        subprocess.run(["jupyter-book", "build", str(book), "--all", "-W"], cwd=WORK, check=True)
        shutil.copytree(book / "_build" / "html", SITE / "book", dirs_exist_ok=True)
        for notebook in NOTEBOOKS.glob("*.ipynb"):
            chapter = SITE / "book" / notebook.with_suffix(".html").name
            html = chapter.read_text(encoding="utf-8")
            chapter.write_text(html.replace(f'href="{PUBLIC_SITE}', 'href="../'), encoding="utf-8")
    print(f"Ready to serve {SITE}")


if __name__ == "__main__":
    build()
