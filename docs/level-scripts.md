# Level scripts and record references (2026-12-05, for joined regions)

Goal: a joined region must run every merged level's scripts (side quests, intros, scripted fights), so the merged
levels' groups, scripts and the references to them are relocated into the base level's object data.

## Runtime layout
- Spawn table [0x03003234]: u16 group count, u16 group offsets; group: u16 item count, u16 item offsets; item: +0 live
  object pointer, +8 record type. **Runtime group g = part group g-1**: runtime group 0 is empty, part group 0 is runtime 1.
- Script blob [0x03003248] = the part's script section as is: u16 count, u16 offsets (from the section start); a script
  is commands `u32 op` + args, length by byte table 0x08058210[op] (op 0 = end, 4 bytes). Dispatcher 0x0800C4E0
  (handler table 0x08050838[op], index = op).
- Level start (0x08031B38): spawn group 0, run script 0; in a 2-player game also group 1 / script 1.
- 0x0800C4AC(group, script): spawns runtime group `group` and runs script `script`; each is skipped when 0, and when 1
  in a 2-player game (0x0800C538). So (group, script) byte pairs are the game's "do this" reference.
- 0x0800C5F8(group, item) -> the live object of runtime group/item (group 0 item 0xFE/0xFF = the players).
- 0x0800C5D0(obj+0xF9?, obj+0xFA) -> an object's own record; record-based triggers read (group, script) from it.

## Script ops (args from +4)
| op | len | args |
|---|---|---|
| 1 | 8 | obj (g,i) [4][5]: activate |
| 2 | 8 | obj [4][5], s16 [6] |
| 3, 4 | 8 | obj [4][5], flag bit [6] set / clear |
| 5 | 8 | dialogue text u16 [4], then run (group [6], script [7]) |
| 9 | 8 | [4] byte (0x08046EEC) |
| 12 | 8 | timer: u16 [4], then (group [6], script [7]) |
| 13 | 8 | obj [4][5] |
| 15 | 8 | [4] byte, [5] flag |
| 16 | 8 | obj [4][5] |
| 18 | 12 | obj [4][5], (group [6], script [7]), s16 [8], u16 [10] |
| 19 | 8 | level change: level [4], entry [5] |
| 21 | 12 | u16 [4], s16 [6], (group [8], script [9])? |
| 22 | 4 | - |
| 25 | 8 | [4] byte |
| 26 | 8 | [4] 0-7 |
| 31 | 16 | obj [4][5], [6]..[9], mode [10], [11], (script [12], group [13]) |
| 32 | 12 | x u16 [4], y u16 [6], obj [8][9], [10] |
| 33 | 16 | x u16 [4], y u16 [6], obj [8][9], [10] [11] [12] -> obj +0x89 +0x8A +0x88 |
| 34 | 12 | obj [4][5], u16 [6] [8] (not coordinates), [10] [11] |
| 35 | 12 | obj [4][5], u16 [6] [8], ... |

## Record-based references (record byte offsets of (group, script), by record type)
2: 16,17 · 3 (door): script 12 (group 0) · 4: 14,15 and 16,17 · 5 (trigger zone): 13,14 · 6: 14,15 · 7: 10,11 ·
10: 9,10 · 11 (enemy): 11,12 · 12: 12,13 · 13: 9,10 · 14: 14,15 · 15: 16,17 · 16: 14,15 · 18: 8,9 · 21: 10,11 ·
23: 10,11 · 37: 9,10. Other types copy a pair into object fields 0x6A/0x6B (enemies) at construction (to map).

## Paths (enemy patrol routes)
- Part section [paths_off:scripts_off]: u16 count, u16 offsets; a path = u32 point count, then 8-byte points
  (x u16, y u16, byte, ff ff ff). Level pixel coordinates: a merged level's paths must move with its block.
- Runtime pointer [0x03003244]; 0x0800C674(path) = point count, 0x0800C68C(out, path, point) = point x, y.
- An object's path id is its field +0x8E (point index +0x8F); set by script op 31 ([8]) and op 34 ([11], with [10]
  -> +0x8D), and by some record constructors (type 2: +0x8D <- record 11; type 4: +0x8D <- record 8).
- pack.py (v296-v300) keeps only the base level's paths and does not move them by the base block's offset; merged
  levels' records still carry their own levels' (group, script) and path numbers, so in a region they point at the
  base level's groups, scripts and paths. Relocating fixes both.

## Validation over all 130 levels (record pairs whose values are in range: group <= groups, script < scripts)
Confirmed pairs (every record in range): 0B (11,12) 1853/1853, 17 (10,11) 600/600, 19 (10,11) 983/983, 15 (10,11),
14 (10,11), 0E (14,15), 0F (16,17), 10 (14,15), 02 (16,17), 04 (16,17), 07 (10,11), 16 (10,11), 22 (10,11),
05 (13,14) 885/916, 0C (12,13) 250/251, 1A (10,11) 366/367, 1D (10,11) 651/652, 21 (10,11) 190/192, 13 (8,9).
