# Region pipeline

One command builds a region, every step from the original ROM up:

    python3 tools/region/build.py tools/region/isengard.build.json ROM WORK_DIR --check SITE_DIR

- `isengard.build.json` is Isengard's recipe: 19 steps in order (border map, joined Flooded Field + Tower Base,
  Orthanc's horns and footprint, the Ring wall, prop scans, the Ring's props, ground, mountains, plain scatter, then
  each stamped place: forge yard, kennels, Fangorn's eaves, the Fords road, war camp, Watchwood, dam; last the region
  file). Each step's `why` says what it adds and in which version it went live.
- Steps whose command, tools and input files haven't changed are skipped, so after a config edit only that step and the
  ones after it run again (an edit to any tool in tools/region re-runs every step that uses one, about 3 minutes).
- `--check SITE_DIR` compares the region file, the mountain layer data and its two atlases with a published site
  (maps/x/R51data.wasm, M51data.wasm, M51r.png, M51g.png). On 2026-12-04 the rebuild matches v293 byte for byte.
- WORK_DIR holds the game's own tiles: keep it out of the repo.

To put a build on the Play Room page: `python3 recomp/playroom/forge-v282.py LIVE.html WORK/pack WORK/dam OUT_DIR V`
(swaps the region file, its tables and the mountain layer), then tools/bytemap/check.sh and tools/test/update-tests.sh.
Not in the recipe yet: the far plain, earth bank and water pictures (drop.py, water.py; they need whole-level pictures
from tools/storymap/cap.py) and the 3D World picture (w3d.py); they change rarely and stay as published.

## Landmarks (tall buildings drawn over the picture)

A landmark is a building taller than the map can hold: its upper part is a picture the page draws over the game's
picture (heroes walk behind it) with its cast shadow, placed to the pixel by matching ground samples. One config per
landmark (`isengard.orthanc.json`: the picture, the block it stands on, the offsets, shadow lean and strength),
`landmark.py REGION_DIR CONFIG OUT` makes its layer.json (the recipe's `landmarks` step), and
`python3 tools/page/landmarks.py recomp/page/src WORK/landmarks/layer.json [more layer.json ...]` puts the list in the
page's landmark module (it draws every one; the hook keeps its v247 name, window.__orthanc). Every landmark needs its
map block to hold the building's lower part and its footprint blocked, as orthanc_block.py does for Orthanc.

## Adding a place to a region

Add a stamps config (`isengard.<place>.json`), add a step after the last stamp step that reads the previous step's
directory, and point `pack`'s input at the new step. Random placements are kept fixed once live: the Ring's props are
`isengard.ring-props.json` (props.py `--freeze` wrote the scattered ones out) and the plain's debris replays
`isengard.scatter-placed.json` (scatter.py `--replay`), so a new orc band or zone never moves what players have seen.

## A new region

Copy the recipe: its border map comes from the same `borders.py` (all regions in one map), its own joins and blocks
replace the Isengard ones, and `isengard.region.json` shows the region config (blocks at their 3D World cells,
`{step}` tokens for earlier steps' outputs).
