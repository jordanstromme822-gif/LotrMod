#!/bin/sh
# Before every publish (Phase 1.5): byte map of the new site (must pass) + change report against the live site.
#   tools/bytemap/check.sh LIVE_SITE NEW_SITE ROM OUTDIR
# Writes OUTDIR/live.json, OUTDIR/new.json, OUTDIR/change.md; exits non-zero if the new byte map fails.
set -e
LIVE=$1; NEW=$2; ROM=$3; OUT=$4; D=$(dirname "$0")
mkdir -p "$OUT"
node "$D/rom-writes.js" "$LIVE" "$ROM" "$OUT/live.json" > "$OUT/live.log" 2>&1 || true   # the live page is what it is
node "$D/rom-writes.js" "$NEW" "$ROM" "$OUT/new.json" > "$OUT/new.log" 2>&1 & NP=$!
wait $NP || { grep -v "404\|WebGL" "$OUT/new.log" | tail -20; echo "byte map FAILED for $NEW"; exit 1; }
grep -E "^(overlap|OVERLAP|byte map)" "$OUT/new.log"
python3 "$D/change_report.py" "$LIVE" "$NEW" "$OUT/live.json" "$OUT/new.json" --out "$OUT/change.md"
