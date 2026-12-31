"""The page that runs the app in the browser. demo/check.mjs tests it in real browsers."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
PAGE = (ROOT / "demo" / "index.html").read_text(encoding="utf-8")


def imported_by(module, found):
    """The modules of samegrid that a module needs, and everything else that it imports."""
    found.add(module)
    others = set()
    tree = ast.parse((ROOT / "src" / "samegrid" / f"{module}.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        names = ([node.module] if isinstance(node, ast.ImportFrom)
                 else [a.name for a in node.names] if isinstance(node, ast.Import) else [])
        for name in names:
            top, _, rest = name.partition(".")
            if top != "samegrid":
                others.add(top)
            elif rest and rest not in found:
                others |= imported_by(rest, found)
    return others


def test_the_page_loads_exactly_the_modules_that_the_app_needs():
    needed = {"__init__"}
    others = imported_by("app", needed)
    listed = re.search(r"const modules = \[(.*?)\]", PAGE)[1]
    assert set(re.findall(r'"(\w+)"', listed)) == needed
    assert not others & {"anndata", "h5py", "pandas", "polars"}
    assert '"examples/example.csv"' in PAGE and (ROOT / "examples" / "example.csv").exists()


def test_all_versions_are_fixed():
    listed = re.search(r"requirements: \[(.*?)\]", PAGE, flags=re.S)[1]
    assert re.findall(r'"([\w-]+)==[\d.]+"', listed) == re.findall(r'"([\w-]+)[^"]*"', listed)
    versions = set(re.findall(r"@stlite/browser@([^/]+)/", PAGE))
    assert len(versions) == 1 and re.fullmatch(r"\d+\.\d+\.\d+", versions.pop())


def test_the_page_may_not_connect_to_other_places():
    allowed = re.search(r'content="connect-src ([^"]+)"', PAGE)[1].split()
    assert allowed == ["'self'", "blob:", "data:", "https://cdn.jsdelivr.net", "https://pypi.org",
                       "https://files.pythonhosted.org"]
    assert '"browser.gatherUsageStats": false' in PAGE
