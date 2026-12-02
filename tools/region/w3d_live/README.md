# 3D World picture of the Isengard region (maps/x/R51.webp)

Draws the whole joined Isengard region (level slot 51, 7392x16000 px) the way the game shows it, for the Story map's
3D World tab. Play Room v282 used it.

Work in a folder `w3/` next to `live/`, a copy of the published Play Room (index.html, maps/x/R51data.wasm, M51*.png,
M51data.wasm). Run from `w3/`:

1. `node cap.js live capt` (one level up, with `SAVE=` and `ROM=`) boots level 51 headless, dumps the runtime palette to
   `capt/pal.json` and saves real game frames at `SPOTS` for checking.
2. `python3 dec.py ../live/maps/x/R51data.wasm` then `python3 idx.py`: the region's two tile layers as palette indices
   (A.npy, B.npy). Each meta is 4x4 tiles, tile = zone list[slot & 1023], h/v flip bits 10/11, palette bits 12-15.
3. `python3 prep.py ../capt/pal.json`: base picture (B over A) plus the mountain layer's inputs as raw files.
4. `python3 holes.py`: pixels where both layers are see-through (the engine leaves the last frame there) take the
   nearest solid ground, so no black holes show round the pools.
5. `python3 grass.py`: the drop's far valley as the plain's own grass with its bushes and stones at random spots. The
   page's plain has terraces that a still picture would show stamped every 680 px.
6. Save the page's two configs next to the scripts: the mountain layer's `const O = {...}` (after `// v255 Isengard's
   mountains`) as `mtn.json`, and Orthanc's (after `// v247 Orthanc's four horns`) as `orthanc.json`.
   `node mtn_full.js ../../lotrmod/recomp/playroom/mountain-layer.js`: runs the page's own mountain drawing (copied
   out of mountain-layer.js between `let drawn = 0;` and `dbg.drawn = drawn;`) over the whole region as one frame.
7. `python3 fin.py full2.png`: Orthanc's shadow and horns. Then downscale to 1848x4000 (LANCZOS, WEBP q88) and
   bump the `?v=` of `src: "maps/x/R51.webp"` in the page.

`python3 cmp.py 0 1 2 ...` (one level up) puts game frames beside the same crops of the picture. Open ground, ruins
and rock match 91-94% of pixels exactly; the drop differs because the game scrolls it at half speed.
