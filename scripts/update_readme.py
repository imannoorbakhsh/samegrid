"""Copy the result tables into README.md and docs/. With --check, fail if one is out of date."""
import argparse
import re
from pathlib import Path


def fill(text, folder):
    for name in re.findall(r"<!-- begin (\S+) -->", text):
        body = (folder / name).read_text().strip()
        text = re.sub(rf"(<!-- begin {re.escape(name)} -->\n).*?(<!-- end -->)",
                      lambda m, b=body: f"{m[1]}{b}\n{m[2]}", text, count=1, flags=re.S)
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    for page in [Path("README.md"), *sorted(Path("docs").glob("*.md"))]:
        old = page.read_text(encoding="utf-8")
        new = fill(old, Path("results"))
        if args.check and new != old:
            raise SystemExit(f"{page} does not match results/. Run scripts/update_readme.py")
        if new != old:
            page.write_text(new, encoding="utf-8", newline="\n")
