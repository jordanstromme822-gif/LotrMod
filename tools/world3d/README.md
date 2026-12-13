# Middle-earth map under the 3D World (v328)

`me_map.py` draws our own reference map (no copied map art): hand-placed geography in miles from Edoras (x east,
y south), mountains, rivers, woods, roads, the Anórien beacons and place names. It then fits the map to the 3D World
arrangement with `anchors.json` (one lore spot per region's `at` screen; uniform scale + offset, least squares) and
prints the `ME_MAP` numbers for `041-world3djs.html`.

    python3 tools/world3d/me_map.py tools/world3d/fit-tiles-v59.json maps/x/middle-earth.webp

`fit-tiles-v59.json` holds the region rectangles (world px) from Jordan's arrangement db v59. To refit after the
arrangement changes, dump `World3D.view.api.regions` (`[r.r.at, r.x, r.y, r.r.w, r.r.h]`) into a new file and paste
the printed numbers into `ME_MAP` (bump the `?v=`). In the page: MAP button, slider 0-100 % (saved in localStorage
`w3d-memap-v1`), `World3D.view.api.meMap(v)` in tests. The ground plane no longer writes depth, so the map never flickers.

## Lore-snapped arrangement (v329, db v60)
Jordan 2026-12-13: "Scale my 3D model to the map, only in the model not in the game". `snap.py SCALE` puts every
region's `at` screen (plus its rooms and bonus screens, see PAR) on its lore spot at SCALE px a mile, Edoras kept at
its region's centre, then pushes overlapping pieces apart (300 px margin). Used 200 px/mile: everything within ~50
miles of its spot (Cirith Ungol, Gorgoroth and Minas Tirith are nudged most; that corner is crowded). ME_MAP is then the
exact transform (x = 200 * -620 + Edoras x ...), not a fit. A new region: add its lore spot to anchors.json and
place its centre at 200 * spot + Edoras centre, nudged off neighbours. Old arrangement: v59 backup in
/mnt/project-files/world3d/v59-arrangement-before-lore-snap.json.
