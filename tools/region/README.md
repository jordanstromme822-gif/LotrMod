# Region pipeline

One command builds a region, every step from the original ROM up:

    python3 tools/region/build.py tools/region/isengard.build.json ROM WORK_DIR --check SITE_DIR

- `isengard.build.json` is Isengard's recipe: 19 steps in order (border map, joined Flooded Field + Tower Base,
  Orthanc's horns and footprint, the Ring wall, prop scans, the Ring's props, ground, mountains, plain scatter, then
  each stamped place: forge yard, kennels, Fangorn's eaves, the Fords road, war camp, Watchwood, dam; last the region
  file). Each step's `why` says what it adds and in which version it went live.
- Steps whose command, tools and input files haven't changed are skipped, so after a config edit only that step and the
  ones after it run again (an edit to any tool in tools/region re-runs every step that uses one, about 3 minutes; the
  configs beside the tools only count for the steps that name them).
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

Fangorn (`fangorn.build.json`, v296) is the second: the four Entwood levels walked as one wood. Its steps:
`props_scan.py` with CMASK=7 (the Entwood's grass walk bytes carry flag bit 8) and SHADOW=1 (each tree keeps its root
shadow), `region.py` (a `land_poly` outline instead of the border map, `land_near` keeps only the land within 640 px of
the walkable wood, `land_to_edge`; earth tones with `outside`/`with`/`patches` lay the groves' own forest floor past the
walk outline and as groves inside it, and their edge with the grass takes the levels' own fringe tiles), `zonefit.py`
(a band whose level fills the 944 lower tiles on its own, like the Entwash, has the new ground's rarest extra tiles
swapped for look-alikes it already loads), `forest.py` (`fangorn.forest.json`: the deep wood packed like the groves,
undergrowth, walkable groves, trails and glades kept clear), `pack.py` with `levels` (the base level's objects whole,
the others' merged into its group 0, doors into the walked levels gone), `doors` and `arrivals` (region-to-region
doors), `base` and `walk_mask`, and `w3d_plain.py` (the 3D World picture). `render.py` draws any step's region.pkl.

Helm's Deep (`helmsdeep.build.json`, v298) is the third: `hornburg.py` joins the Hornburg and its Valley as one block and
leaves open what the region's ground should cover, `region.py` lays the Coomb's grass with dark patches (`blobs`), the
Deep's dark ground (`inside`), and the Isen and the Deeping Stream (`paths`), `mountains.py` grows the White Mountains
(`block_void`, `open` with `open_wobble` for the Fords pass), `zonefit.py` and `pack.py` (`at` for a level placed inside a
block, `drop_off_land`), and `w3d_preview.py` (the 3D World picture straight from the mountains preview).
`python3 tools/page/mountains.py recomp/page/src WORK/mountains LEVEL V --out SITE` puts a region's mountain layer in the page. v299 adds a `stamps` step (`helmsdeep.stamps.json`: Helm's Dike, burnt farms, the Glittering Caves' mouth from
the Rohan maps' own art), the road as a trodden-grass `track` tone and the Fords' eyot (`islands`).

Edoras (`edoras.build.json`, v300) is the fourth: the seven Rohan levels (108-114, Edoras, the Gap, the Fields, the
Hills, the Deeping Outskirts, the Plains, the Snowbourne Trail) each in its own zone (no two fit one VRAM tile set).
New options: region.py tone `warm` (keep only tiles whose mean (r+g)/2-b is in range, for straw and earth), mountains
`key` must avoid a palette row the sky keyframes rewrite (Rohan's row 14), pack `walk_shape: "blocked"` (wall shapes
copy only blocked or open, for tile sets with few wall shapes left), and pack `aliases`: other story-start levels
(109 Edoras Fields, 113 Plains) load the same region with their own start spot and first zone. An alias uses the base
level's objects, not its own: with its own scripts the level turns on the BG3 water layer (level entry words 17-18),
which writes into VRAM over the region's ground tiles (slots 159-222). `tools/join/cells.py` SWAP needs each tile set's
empty tile (Rohan's is 49).

Regions next to each other must sit in different halves of the storage window (pack `base`: 0x1C80000 for the first
half, up to 2 MB, `table_room` 32 there; 0x1E80000 for the second, up to 1.5 MB), so walking between them never rewrites
the map the game is reading. `python3 tools/page/regions.py recomp/page/src WORK/pack [...] --v V` puts built region
files into the page modules (table entries, sizes), then tools/page/build.py builds the page.

Copy the recipe: its border map comes from the same `borders.py` (all regions in one map), its own joins and blocks
replace the Isengard ones, and `isengard.region.json` shows the region config (blocks at their 3D World cells,
`{step}` tokens for earlier steps' outputs).

Dunharrow (`dunharrow.build.json`, v306) is the fifth: Harrowdale, the Stair of the Hold, the Firienfeld and the Dimholt
(levels 32, 34, 30, 31), one zone each. Build it from the lore-palette ROM: `python3 tools/region/lore_rom.py ROM LORE.gba`,
then `build.py tools/region/dunharrow.build.json LORE.gba WORK`. New options: region.py tone `gr` (mean g - r range) and
block `void_sky` (a level's empty sky spots become the void, so mountains `block_void` covers them), cells.py SWAP for
tile set 0x088AB7C4 (empty tile 4). The v307 art pass added region.py `void_polys`/`land_polys`, blobs' rag and
clearance, `near_follow`, `band_w`/`band_sm`, per-river `margin`; mountains.py `bite`, `clear_tones`, `terrace_max`,
`edge_shift`, `fill_holes`, `no_lone_rock`, `bank_holes`, `block_void` as a list; zonefit.py `rim_swappable` (all opt-in).

The Dimholt (`dimholt.build.json`, v308) is the sixth: the Road, Dwimerberg Base and Mountain, the Campsite and the Glen
(levels 23, 20, 21, 19, 22), one zone each, built from the plain ROM. New options: mountains.py `under_dark` (only the
darkest share of the plain tiles goes under the rock) and `void_rock` (every void spot not water or open becomes rock,
so no tile-0 squares show), ridge_ends.py `ridge_brown` (earthy cliff faces count as rock), pack_objects.py finds a
campfire in part 0's first group, cells.py SWAP for tile set 0x08862070 (empty tile 764).
The Dimholt's art pass (v309) uses `forest.py` for open country: no `walk` (all ground open, no deep wood), groves
`walkable_only`, per-pass `tones`/`area`/`p`, `keep_heights`, and `place` for trees in front of cut cliff ends.
Anorien (`anorien.build.json`, v311) is the seventh: the West and East Beacon (levels 90, 91, one tile set) side by
side on the plain, the Great West Road below them, one zone. Recipe JSONs come from `anorien_gen.py` (run it after
editing it). New region.py options: `ground_walkable` (new open ground takes no wall bits from its tiles' voted
collisions), tone `specks` (no tiles with grey pebbles or pale bars), `pale_clean` (pale stone tiles the edge passes drop
on the new ground take a tile of the tone there). Region doors along the road to Edoras' new east pass.
Mindolluin (`mindolluin.build.json`, v312) is the eighth: the five non-battle levels of Pelennor B (100, 103, 105,
107, 102) in a stair of row bands down the mountain, one zone each, from `mindolluin_gen.py`. New: mountains.py
`rock_fill` (deep rock gaps take a shadow colour, not the ground under them), tone `warm` for any tone, `specks`
`lum_lo`/`red_hi`/`blue_hi`, pack `campfire_entry`, region.py `TONE_DUMP`.
The Pelennor (`pelennor.build.json`, v313) is the ninth: the six battle fields of the first Pelennor tile set in six row
bands from `pelennor_gen.py`; band gaps of at least 17 cells (zone margins). New: tone `max_tiles`; v314 pack
`slot_order: "search"` and forest `forest_max_a` (props across many zones); forest `gap` is in 8 px spots.
The Pelennor camps (`camps.build.json`, v315) are the tenth: 101, 99, 106, 104 of Pelennor B from `camps_gen.py`. New:
pack `split_far` (a tile in zones that aren't neighbours gets a copy per run of zones, so full zones fit), zonefit
`fit_max_a`, region `near_follow` with warmth limits, and tone `dry_own` for a track whose tiles a patch tone shares.
Minas Tirith (`city.build.json`, v316) is the eleventh: the city tile set's 69 Gates (slot), 73 Tier Three, 72 Tier
Four and 71 Streets from `city_gen.py`, walled levels joined by paved streets through the hill. New: mountains
`void_b` (a spot is void only when layer B is empty too) and `rock_under` (rock under an edge piece's see-through
pixels), tone `not_ids`, cells SWAP for the city set (empty tile 26), walkcheck counts layer B, forest works with one
plain tone, level_scripts op 60.
The Anduin (`anduin.build.json`, v317) is the twelfth: the Corsair levels 2 Camp (slot), 3 Chase, 0 Banks and 1 Campsite
from `anduin_gen.py`, on two banks of a page-drawn river. New: region `shore_lum_hi` (no bright boulder bits in the
shore lip), mountains `quiet_block_void` (a level's own see-through spots seed no rock outside it), level_scripts record
0x1E and op 27. Level 0 is walked, not aliased (the game also uses 0 for the story screens).
The White Mountains (`whitemts.build.json`, v319) are the thirteenth: levels 128, 126, 122, 125, 129, 124, 127 and the
123 Campsite (slot) from `whitemts_gen.py`, valleys between peaks. New: tone `snow`, region `land_paths` (land only
near polylines), block `void_ids` and `unframe`, mountains `terrace_rows`, `open_land_only` and `open_keeps_block_void`,
pack `move_doors` (a level's story doors moved together; their touch boxes are far bigger than w x h).
Morgul Vale (`morgul.build.json`, v320) is the fourteenth: levels 79, 76, 78, 77, 74, 80 and the 75 Campsite (slot)
from `morgul_gen.py`, joined by gorge roads. New: tone
`one_palette`, mountains `bite_blue`, `rock_under_reach/min/max` and `under_own_banks`, pack `entry_words` (75's back
layer off), alias `entries_from` and `campfire_offsets`.
Cirith Ungol (`cirith.build.json`, v321) is the fifteenth: levels 12, 8, 10, 13, 6, 9 and the 7 Campsite (slot) from
`cirith_gen.py`, one row band each, cliff ways in switchbacks. New: region `framefix` (clears level frames across openings
whatever the tiles), tone `stone` with green/blue limits, pack level `part`, level_scripts record 0x24 and op 10.
Gorgoroth (`gorgoroth.build.json`, v322) is the sixteenth: levels 42, 43, 41 and the 40 Campsite (slot) from
`gorgoroth_gen.py`, an open ash plain with rock ridges along the levels' sides. New: mountains `recolour` used to tint the
Cirith rock source to Mordor's ash, level_scripts record 0x1B.
Mount Doom (`doom.build.json`, v323) is the seventeenth: the 27 Foot and 29 Slopes on ash round the cone and the 26
Campsite (slot) on a ledge walled off by rock, from `doom_gen.py`. New: pack `margin` 6 with a zone cut through a level,
region `pad`, mountains `bite_keeps_open` and `road_wobble`, tone `not_ids` for ash, level_scripts record 0x30.
The Black Road (`blackgate.build.json`, v324) is the eighteenth: 60 North (slot) and 59 Black Road from
`blackgate_gen.py`, olive and grass tones with a track on the road, empty fields cut out with `void_polys`; the Black
Gate (58, one part per hero) stays a story level.

The Paths of the Dead (`paths.build.json`, v325) is the nineteenth: 88 Grey Vapors (alias), 87 Dark Paths, 85 Black
Chasm and 86 Campsite (slot) from `paths_gen.py`, joined by tunnels (`land_paths`) through rock grown from the caves'
own roof (`rock_pal` 13, `rock_dark`, `rock_fill_floor`, `seam_rock`, `bite_no_walk`, `keep_level_walk`).

The Mines of Moria (`moria.build.json`, v326) is the twentieth: 82 Hall Top (slot), 83 Long Stairs and 81 Hall
(aliases: the halls' own doors land there) and 84 Treasure Hoards (walked, by a passage from the Long Stairs) from
`moria_gen.py`, one band per hall, in flat rock (`rock_solid`: the halls' own 16, 0, 0 past their walls). A region
with aliases needs `tools/page/mountains.py --also` listing them, or its rock is not drawn in those slots.

The Harlond (`harlond.build.json`, v327) is the twenty-first: 25 Minas Tirith Docks (slot, own tile set 0x0888C7C4,
empty tile 13) from `harlond_gen.py`, with the Anduin north of it and a road east to the story's door to the Outpost
(107). The moored flagship the level's edges cut is cleared to the river by a per-column `clear`; its pier went with
it, so pack `move_entries` puts the arrival on the quay. A river region whose water is page-drawn needs its
`water.png` (`tools/region/water.py`, here the Anduin's own as v317) before `tools/page/mountains.py`, or the river is
black. New options: mountains `water_under`, `crumbs_river`, region `shore_plain`, pack `move_entries`
(docs/findings.md).

Pelargir (`pelargir.build.json`, v330) is the twenty-second: 24 Anduin Docks (slot, own tile set 0x088852B0, empty tile
113) from `pelargir_gen.py`. The Corsair flagship's gangway is the story's door on (-> 15), so the ship stays whole: the
level sits at the region's top-left corner (its `land_poly` starts inside the level, so the bounds add no ground past
its top and left edges and the ship runs to the map's edge as in the game). A road east ends at a door back to the
Anduin Campsite (level 1, entry 0). New options: mountains `void_near_river`, region `bank_no_red`.

Amon Sûl (`amonsul.build.json`, v331) is the twenty-third: 121 Amon Sûl, Weathertop (slot, own tile set 0x08AE5390,
empty tile 0) from `amonsul_gen.py`. The ring's black sky is the hill's rock (`block_void`, `void_b` keeps the arches,
`void_rock`), the rock bites its cut sides, and a gap cut through the ring's south side (`clear`) opens on a slope with
a path down to the hill's foot, where the ring's story door (-> 0) now stands (`move_doors`). New mountains option
`rock_under_sky`: rock under every layer-B piece over an empty layer-A spot (not only by the rock's edge), and under a
pillar whose ground tile shows the sky (layer A gives way to the rock, the pillar stays in B).

## The 3D World (Story map) and regions

Each region's picture and screen offsets sit in `W3R` (module 041-world3djs). Since v310 each entry also lists its
`doors` (region px, from the pack config's doors, with the other region's `at`): the 3D World draws one gold arc per
region-to-region door pair and hero paths go door to door; links between two region screens are not drawn. A region is
placed from its `at` screen's move in Jordan's 3D World arrangement (db doc `world3d-arrange`, field `moves`).
`world3d-moves-v310.json` is the v310 arrangement: the Rohan regions laid out side by side by lore and door (Isengard,
Fangorn to its east, Helm's Deep below Isengard's south road, Edoras east of Helm's Deep, Dunharrow below Edoras,
the Dimholt east of Dunharrow, the Paths of the Dead screens beside the Dark Door; v311: Anórien east of Edoras on the Great West Road, the Paths
screens moved east to clear it; saved as world3d-arrange v45; v312: Mindolluin east of Anórien, Minas Tirith's screens to its north-east; world3d-arrange v46; v313: the Pelennor Fields below Mindolluin, v47; v317: the Anduin south of the Pelennor). A new region needs its `doors` and
a move for its `at` screen (and its other screens) that puts it next to its neighbours without overlapping them.
