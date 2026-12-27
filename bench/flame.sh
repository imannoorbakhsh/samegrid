#!/bin/bash
# Flamegraphs of the old and the new compare(), and the difference between them.
#   FLAMEGRAPH=~/FlameGraph uv run bash bench/flame.sh
# Set PERF to a perf program to also save perf's own view of where the time goes.
# Needs Linux, uvx, perl and a clone of https://github.com/brendangregg/FlameGraph
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
: "${FLAMEGRAPH:?set FLAMEGRAPH to the FlameGraph folder}"
out=results/bench
svg=docs/flame
calls=${CALLS:-8}
versions=${VERSIONS-old new}  # empty: only draw the difference again
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out" "$svg"

title() { [ "$1" = old ] && echo "Before: compare() smooths every shuffle" \
                         || echo "After: compare() smooths every sample once"; }

for v in $versions; do
  uvx py-spy record --native --function --rate 400 --format raw -o "$tmp/$v.raw" \
    -- "$(which python)" bench/loop.py "$v" cells "$calls"
  python bench/clean_stacks.py "$tmp/$v.raw" "$out/$v.folded" | tee "$out/$v.shares.txt"
  "$FLAMEGRAPH/flamegraph.pl" --title "$(title "$v")" --width 1000 --hash \
    "$out/$v.folded" > "$svg/$v.svg"
  if [ -n "${PERF:-}" ]; then
    # The wheels have no frame pointers, so perf cannot follow the calls. Self time is fine.
    "$PERF" record -q -F 399 -e cpu-clock:u -o "$tmp/$v.perf" \
      python bench/loop.py "$v" cells "$calls" > /dev/null
    "$PERF" report -i "$tmp/$v.perf" --stdio --sort symbol 2> /dev/null \
      | awk '/^ +[0-9.]+%/ && ++n <= 8' | sed -E 's/ +- +-? *$//' > "$out/$v.perf.txt"
  fi
done

# -n, because the new version is faster and has fewer samples.
for v in old new; do
  python bench/clean_stacks.py "$out/$v.folded" "$tmp/$v.aligned" --align > /dev/null
done
"$FLAMEGRAPH/difffolded.pl" -n "$tmp/old.aligned" "$tmp/new.aligned" \
  | "$FLAMEGRAPH/flamegraph.pl" --title "Change in share of time, widths from the new version" \
    --width 1000 > "$svg/diff.svg"
"$FLAMEGRAPH/difffolded.pl" -n "$tmp/new.aligned" "$tmp/old.aligned" \
  | "$FLAMEGRAPH/flamegraph.pl" --title "Change in share of time, widths from the old version" \
    --width 1000 --negate > "$svg/diff_old.svg"
