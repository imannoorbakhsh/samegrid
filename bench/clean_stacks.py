"""Clean folded stacks from py-spy: python clean_stacks.py raw.folded clean.folded [--align]

Only stacks inside compare() are kept, so imports and making the data are left out.
Frames of the Python program itself, of libc and of unknown addresses are dropped. This
Python has no debug symbols, so py-spy gives those frames wrong names. The frames above
them stay, so no time is lost.

--align prepares two files for difffolded.pl. It renames compare_reference() to compare()
and cuts line numbers, else the two versions do not line up.
"""
import re
import sys
from collections import Counter
from pathlib import Path

NOISE = re.compile(r"\((python3\.\d+|libc\.so\.6)\)$|^0x")


def clean(text, align=False):
    out = Counter()
    for line in text.splitlines():
        stack, count = line.rsplit(" ", 1)
        frames = [f for f in stack.split(";") if not NOISE.search(f)]
        start = [i for i, f in enumerate(frames) if re.match(r"compare(_reference)? \(", f)]
        if not start:
            continue
        frames = [re.sub(r"\((?:[^()]*/)?([^/()]+)\)$", r"(\1)", f) for f in frames[start[0]:]]
        frames = [re.sub(r"\.cpython-[^)]*\.so|-[0-9a-f]+\.so", ".so", f) for f in frames]
        if align:
            frames = [re.sub(r":\d+\)$", ")", f) for f in frames]
            frames = [f.replace("compare_reference", "compare").replace("(reference.py)",
                                                                        "(core.py)")
                      for f in frames]
        out[";".join(frames)] += int(count)
    return "".join(f"{s} {n}\n" for s, n in sorted(out.items()))


def shares(text, top=8):
    """Share of samples by the innermost frame."""
    leaf = Counter()
    for line in text.splitlines():
        stack, count = line.rsplit(" ", 1)
        leaf[stack.split(";")[-1]] += int(count)
    total = sum(leaf.values())
    return [f"{n / total:6.1%}  {name}" for name, n in leaf.most_common(top)], total


if __name__ == "__main__":
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    text = clean(source.read_text(), "--align" in sys.argv)
    target.write_text(text)
    lines, total = shares(text)
    print(f"{target.name}: {total} samples in compare(), by innermost function")
    print("\n".join(lines))
