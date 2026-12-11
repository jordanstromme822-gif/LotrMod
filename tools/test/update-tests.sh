#!/bin/bash
# Scripted test runs for every update (Phase 1.5, 2026-12-03). One command, a PASS/FAIL line per check:
#   tools/test/update-tests.sh SITE OUTDIR
# 1. walk-1p   1-player: boot through the menus into the Isengard region, warp to each area in WARPS, walk; the hero must move
# 2. walk-p2   the same as a 2-player game
# 3. cards     page writes into game memory from both walks (tools/bytemap/page_cards.py)
# 4. online    two pages playing online with each other: both pages' sync hashes must match, no error banner
# 5. save-load 1-player from a story level through a level change into the region, auto-save, leave, reload: back in the region
# 6. doors     walk into Orthanc's door (-> 57) and the tunnel mouth (-> 54), 1-player and 2-player: the right level, a picture, no errors
# Pictures and logs go to OUTDIR. Takes ~16 minutes (long run: cloud). ROM /tmp/rc/perf/orig.gba, save = the 2026-11-20 backup.
SITE=$1; OUT=$2; D=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$(dirname "$D")")
[ -z "$SITE" ] || [ -z "$OUT" ] && { echo "usage: update-tests.sh SITE OUTDIR"; exit 2; }
mkdir -p "$OUT"
export SAVE=${SAVE:-/mnt/project-files/save-backups/save-backup-202611201056-before-gandalf-gear.json}
# one warp per joined area of the region: Campsite road, the Ring's west interior (forge), north (dam), west road (war camp), Gate
WARPS=${WARPS:-"5000,9000;4900,10000;5250,8000;4500,7000;5760,12200"}
WALK=${WALK:-"ArrowLeft;ArrowRight;ArrowUp;ArrowUp;ArrowDown"}
fails=0
res() { if [ "$2" = 0 ]; then echo "PASS $1"; else echo "FAIL $1  ($3)"; fails=$((fails+1)); fi; }
walk() {   # name, extra env
  env $2 PASSES=1 INJ="$R/tools/bytemap/page-watch.js" PROBE="$R/tools/bytemap/page-dump.js" SHOT="$OUT/$1" WARPS="$WARPS" WALK="$WALK" WMS=3000 WAIT=6000 \
    timeout 600 node "$D/region-walk.js" "$SITE" 51 10 > "$OUT/$1.log" 2>&1
  grep '^probe' "$OUT/$1.log" | sed 's/^probe //' > "$OUT/$1.cards.json"
  python3 - "$OUT/$1.log" <<'E'
import sys, json
L = open(sys.argv[1]).read().split('\n')
err = [l for l in L if l.startswith('pageerror')]
b = [json.loads(l.split(' ', 1)[1]) for l in L if l.startswith('before ')]; a = [json.loads(l.split(' ', 1)[1]) for l in L if l.startswith('after ')]
moved = [x != y for x, y in zip(b, a)]
why = []
if err: why.append('page errors: ' + err[0][:100])
if not b or len(a) != len(b): why.append('never reached the walks')
elif not all(moved): why.append('hero did not move at warp(s) %s' % [i for i, m in enumerate(moved) if not m])
print('; '.join(why)); sys.exit(1 if why else 0)
E
}
m=$(walk walk-1p "ONEP=1"); res walk-1p $? "$m"
m=$(walk walk-p2 "P2=0,1"); res walk-p2 $? "$m"
python3 "$R/tools/bytemap/page_cards.py" "$SITE" "$OUT/walk-1p.cards.json" "$OUT/walk-p2.cards.json" --out "$OUT/cards.json" > "$OUT/cards.log" 2>&1; c=$?
res cards $c "$(tail -n1 "$OUT/cards.log")"
SHOT="$OUT/online" WAIT=20000 timeout 600 node "$D/online-pair.js" "$SITE" > "$OUT/online.log" 2>&1
m=$(python3 - "$OUT/online.log" <<'E'
import sys, json
L = open(sys.argv[1]).read().split('\n')
s = [l for l in L if l.startswith('sync after ')]
if not s: print('never got in sync'); sys.exit(1)
dec = json.JSONDecoder(); t = s[0][len('sync after '):]; A, i = dec.raw_decode(t); B, _ = dec.raw_decode(t[i:].lstrip())
why = []
if not A or not B or not A.get('hs') or not B.get('hs'): why.append('no hashes')
else:   # (2026-12-11) compare the frames both pages sampled: one page's last two samples can sit one step ahead of the other's
    a_, b_ = dict(map(tuple, A['hs'])), dict(map(tuple, B['hs'])); both = sorted(set(a_) & set(b_))
    if not both or any(a_[f] != b_[f] for f in both): why.append('hashes differ %s / %s' % (A['hs'], B['hs']))
if (A or {}).get('banner') or (B or {}).get('banner'): why.append('banner: %s %s' % ((A or {}).get('banner'), (B or {}).get('banner')))
if any(l.startswith('pageerror') for l in L): why.append('page errors')
print('; '.join(why)); sys.exit(1 if why else 0)
E
); res online $? "$m"
SHOT="$OUT/saveload" RELOAD=1 timeout 600 node "$D/region-late.js" "$SITE" "$OUT/saveload" > "$OUT/saveload.log" 2>&1
m=$(python3 - "$OUT/saveload.log" <<'E'
import sys, json
L = open(sys.argv[1]).read().split('\n')
r = [l for l in L if l.startswith('r ')]
if not r: print('never reloaded'); sys.exit(1)
dec = json.JSONDecoder(); t = r[-1].split(' ', 2)[2]; s, _ = dec.raw_decode(t)
why = []
if s.get('lv') != 51 or s.get('st') != 1: why.append('after reload: level %s state %s (want 51, in play)' % (s.get('lv'), s.get('st')))
if any(l.startswith('pageerror') for l in L): why.append('page errors')
print('; '.join(why)); sys.exit(1 if why else 0)
E
); res save-load $? "$m"
# doors: warp beside each covered door of the region and walk up into it (the four runs go side by side)
# name:warp:level(:walk ms): the tunnel mouth is ~40 px up, more than a 4 s walk covers when four browsers share the
# cloud machine (it walked 15-28 px and failed; 9 s reaches it in both modes)
DOORS=${DOORS:-"orthanc:5745,10450:57 tunnel:5505,10790:54:9000"}
for d in $DOORS; do IFS=: read n xy want wms <<< "$d"
  for mode in 1p p2; do
    if [ $mode = 1p ]; then e="ONEP=1"; ms=4000; else e="P2=0,1 BOTH=1"; ms=6000; fi
    [ -n "$wms" ] && ms=$wms
    # v302: both doors stand in Tower Base, whose story start now runs when a hero first steps onto it and holds the
    # hero ~150 frames (2.5 s; headless with four browsers that is over a minute): walk until the level changes
    ( env $e SHOT="$OUT/door-$n-$mode" WARPS="$xy" WALK=ArrowUp WMS=${DOORWALK:-240000} UNTIL_LEVEL=1 WAIT=1000 DOORWAIT=10000 \
        timeout 600 node "$D/region-walk.js" "$SITE" 51 10 > "$OUT/door-$n-$mode.log" 2>&1 ) &
  done
done; wait
m=$(python3 - "$OUT" $DOORS <<'E2'
import sys, json, os
from PIL import Image, ImageStat
out, why = sys.argv[1], []
for d in sys.argv[2:]:
    n, xy, want = d.split(':')[:3]
    for mode in ('1p', 'p2'):
        k = 'door-%s-%s' % (n, mode); L = open(os.path.join(out, k + '.log')).read().split('\n')
        lv = [json.loads(l.split(' ', 2)[2]) for l in L if l.startswith('level ')]
        if any(l.startswith('pageerror') for l in L): why.append(k + ': page errors')
        if not lv: why.append(k + ': never reached the door'); continue
        if lv[-1].get('lv') != int(want) or lv[-1].get('st') != 1: why.append('%s: level %s state %s (want %s, in play)' % (k, lv[-1].get('lv'), lv[-1].get('st'), want))
        try:
            im = Image.open(os.path.join(out, k + '-k0.png')).convert('L'); w, h = im.size
            if ImageStat.Stat(im.crop((0, h // 10, w, h * 85 // 100))).mean[0] < 20: why.append(k + ': black picture inside')
        except OSError: why.append(k + ': no picture')
print('; '.join(why)); sys.exit(1 if why else 0)
E2
); res doors $? "$m"
[ $fails = 0 ] && echo "update tests: PASS" || echo "update tests: $fails FAILED"
exit $fails
