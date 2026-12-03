# The Play Room page as modules (Phase 1.5, 2026-12-03)

`src/` is the live page (v293 when made) cut into 50 modules: the head and stylesheet, the inlined EmulatorJS
stylesheet, the markup, the main script in 33 feature pieces (buildGame, startGame, wideP2, sky, torches, HD Backpack,
Forge/Shrine ...), and each later script (hdMenusJs, world3dJs, seamlessJs, campfireJs, autosaveJs ...).
`src/MODULES.md` lists them with what each touches.

Each module starts with a generated header (`//@ ` lines, `<!--@ ` in HTML): its feature, the page lines it came from,
the ROM offsets it writes, the game IWRAM/EWRAM offsets it touches, the `window.__` names it sets and reads, and the page
elements it looks up. The build drops the headers, so the built page is byte for byte what the modules hold.

## Making a page update
1. `python3 tools/page/build.py recomp/page/src /tmp/x.html --check LIVE/index.html` — the modules must match the live
   page. If they don't (an update was published by patching the page), re-split the live page first:
   `python3 tools/page/split.py LIVE/index.html recomp/page/src --version vNNN`.
2. Change the module(s) that own the feature (the header says what each touches; MODULES.md finds the right one).
3. `python3 tools/page/build.py recomp/page/src NEW_SITE/index.html`, then re-split NEW_SITE/index.html into src so the
   headers are current, and commit src with the change.
4. Before publishing: `tools/bytemap/check.sh LIVE NEW ROM OUT` (byte map must pass; read the change report) and
   `tools/test/update-tests.sh NEW OUT2` (all PASS).

The older recomp/playroom/*.py scripts patch the page text; they still work on a built page, and a re-split afterwards
keeps src in step. New work edits modules directly.
