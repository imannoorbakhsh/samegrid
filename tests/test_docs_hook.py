import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("mkdocs")
ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from docs_hook import SOURCE, fill, site_links  # noqa: E402

README = ("# t\n\nabout\n\n## One\n\n<!-- begin x -->\n| a |\n<!-- end -->\n\n"
          "[d](docs/d.md) [r](results/r.md)\n")


def test_sections_are_filled_and_links_fixed():
    out = fill("top {{ readme: One }}", README)
    assert "| a |" in out and "<!--" not in out
    assert "[d](d.md)" in out and f"[r]({SOURCE}results/r.md)" in out
    assert fill("{{ readme: intro }}", README) == "# t\n\nabout"


def test_links_out_of_docs_work_on_the_site():
    out = site_links("![m](../figures/m.png) [t](../results/t.md) [l](limits.md)")
    assert out == f"![m](figures/m.png) [t]({SOURCE}results/t.md) [l](limits.md)"


def test_every_page_uses_headings_that_exist():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    used = 0
    for page in (ROOT / "docs").glob("*.md"):
        text = page.read_text(encoding="utf-8")
        used += len(re.findall(r"\{\{ readme:", text))
        assert "{{" not in fill(text, readme)
    assert used >= 6


def test_renamed_heading_stops_the_build():
    with pytest.raises(KeyError):
        fill("{{ readme: Gone }}", README)
