#!/bin/bash
# Windows (Git Bash) port of regen.sh + build-shards.sh + relink.sh (2026-12-23, Stromme): the same steps, with
# emsdk latest, the patched gbarecomp tree, weblinkrt/rtmix and cobios_gen in $TC (see README "Windows build box"),
# gba_recompile built for node (no native compiler on the PC).
# The hook entry scripts assemble ARM code with llvm-mc, which emsdk's LLVM can't (wasm/x86 only): CONFIG=<a published
# game-link.txt> starts from its entries instead (the live engine's own list).
# usage: [CONFIG=game-link.txt] bash regen-win.sh <page rom> <tag>   -> $TC/gen<tag>, $TC/one<tag> (rotk-link.js, rotk-link-0/1/2.wasm, game-link.txt)
set -e
ROM=$1; T=$2
TC=${TC:-C:/Users/jorda/lotrmod-work/toolchain}; REPO=${REPO:-$(cd "$(dirname "$0")/../../.." && pwd -W 2>/dev/null || pwd)}
source $TC/env.sh
export PYTHONUTF8=1
cd $TC
head -c 16777216 $ROM > link$T.gba
S=$(sha1sum link$T.gba | cut -c1-40)
python - "$S" "$T" "$REPO" "$TC" <<'P'
import sys
sha, T, repo, tc = sys.argv[1:5]
import os
cfg = os.environ.get('CONFIG')   # a published game-link.txt: its hook entries as they are (no ARM assembler here)
t = open(cfg or repo + '/recomp/link/game-link.toml').read()
t = t.replace('dd6d504c587ce487c983968f4f01748457b30ed8', sha).replace('path = "bios.bin"', 'path = "%s/bios.bin"' % tc).replace('path = "game.gba"', 'path = "%s/link%s.gba"' % (tc, T))
open('%s/game-link%s.toml' % (tc, T), 'w').write(t)
P
if [ -z "$CONFIG" ]; then
python $REPO/recomp/orcslots/linkfuncs.py $REPO/tools/orcslots/orcslots.sym game-link$T.toml
python $REPO/recomp/link/turn16funcs.py $REPO/tools/turn16/turn16.sym game-link$T.toml
python $REPO/recomp/link/feelfuncs.py game-link$T.toml
python $REPO/tools/bigmap/bigmapfuncs.py game-link$T.toml
python $REPO/recomp/link/autosavefuncs.py $REPO/tools/autosave/autosave.sym game-link$T.toml
python $REPO/tools/levelscripts/levelscripts.py --funcs game-link$T.toml
fi
rm -rf gen$T && node build-recompile/gba_recompile.js --rom link$T.gba --config game-link$T.toml --codegen-shards 8 --out gen$T > gen$T.log 2>&1
python $REPO/recomp/orcslots/genpatch.py gen$T $REPO/tools/orcslots/orcslots.sym | tail -1
python $REPO/recomp/link/champpatch.py gen$T
rm -rf one$T && mkdir one$T && cd one$T
G=$TC/gbr
FL="-std=c++20 -mtail-call -include $TC/emcompat/compat.h -DGBARECOMP_NATIVE_RAM_CODE_VIEWS=1 -I$G/src/armv4t -I$G/src/gba -I$G/src/runtime -I$G/src/debug -I$G/external/arm-recomp-core/profiles/armv4t_gba"
ls $TC/gen$T/*.cpp | xargs -P${JOBS:-8} -I{} sh -c "em++ $FL $EXTRA_FLAGS -O1 -g0 -c {} -o \$(basename {} .cpp).o"
for f in $REPO/recomp/link/link_main.cpp $REPO/recomp/link/mixer_hook.cpp $REPO/recomp/link/shim-one.cpp; do em++ $FL $EXTRA_FLAGS -fwasm-exceptions -O2 -c $f -o $(basename $f .cpp).o; done
# the link line is relink.sh's own (its flags and exports), with the box's paths swapped for these
RT=$TC/rtmix
LINK=$(grep -A20 '^em++ -O2' $REPO/recomp/link/one/relink.sh | sed -n '1,/-o rotk-link.js/p' | sed -e 's#\$RT#'$RT'#g' -e 's#\${EXTRA_EXPORTS}#'"$EXTRA_EXPORTS"'#g' | tr -d '\\\n')
eval "$LINK"
python -c "
d=open('rotk-link.wasm','rb').read(); n=3; h=-(-len(d)//n)
[open('rotk-link-%d.wasm'%i,'wb').write(d[i*h:(i+1)*h]) for i in range(n)]; print(len(d))"
cd $TC
sed -e "s/$S/dd6d504c587ce487c983968f4f01748457b30ed8/g" -e "s#path = \"$TC/bios.bin\"#path = \"bios.bin\"#" -e "s#path = \"$TC/link$T.gba\"#path = \"game.gba\"#" -e 's/^view_width = .*/view_width = 320/' game-link$T.toml > one$T/game-link.txt
echo REGEN $T DONE
