"""MkDocs hook: put sections of README.md into the pages, so the text exists only once."""
import re
from pathlib import Path

from mkdocs.structure.files import File

ROOT = Path(__file__).parents[1]
SOURCE = "https://github.com/imannoorbakhsh/samegrid/blob/main/"


def sections(text):
    """README parts by heading. The part above the first heading is called intro."""
    parts = re.split(r"^## (.+)\n", text, flags=re.M)
    return {"intro": parts[0].strip()} | {
        name.strip(): body.strip() for name, body in zip(parts[1::2], parts[2::2], strict=True)}


def fill(markdown, readme):
    parts = sections(readme)

    def part(match):
        body = parts[match[1]]  # a KeyError stops the build if a README heading was renamed
        body = re.sub(r"\n?<!-- .*? -->\n?", "\n", body)
        body = body.replace("](docs/", "](")
        return body.replace("](results/", f"]({SOURCE}results/")

    return re.sub(r"\{\{ readme: (.+?) \}\}", part, markdown)


def on_files(files, config):
    for path in sorted((ROOT / "figures").glob("*.png")):
        files.append(File(f"figures/{path.name}", str(ROOT), config["site_dir"], True))
    # The page that runs the app in the browser, and the files that it loads.
    for path in [ROOT / "demo/index.html", ROOT / "examples/example.csv",
                 *sorted((ROOT / "src/samegrid").glob("*.py"))]:
        files.append(File(path.relative_to(ROOT).as_posix(), str(ROOT), config["site_dir"], True))
    return files


def site_links(markdown):
    """Links that work on GitHub from docs/, changed to links that work on the site."""
    markdown = markdown.replace("](../figures/", "](figures/")
    return re.sub(r"\]\(\.\./", f"]({SOURCE}", markdown)


def on_page_markdown(markdown, **_):
    return fill(site_links(markdown), (ROOT / "README.md").read_text(encoding="utf-8"))
