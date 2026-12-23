# Level scripts in joined regions (2026-12-05)

Goal (Jordan, 2026-11-24: each hero's story line is preserved): a joined region runs every merged level's scripts
(side quests, intros, scripted fights), not only the base level's. Built by `tools/region/pack_objects.py`
`merge_scripted` (PACK.json `"scripts": true`), `tools/region/level_scripts.py` (renumbering) and
`tools/levelscripts` (two hooks compiled into the engine).

## Level object data (the game's)
- Object blob (table 0x0806C0F0 + 12 * level, +4): u16 sub table offset, u16 entry count, 8-byte entries; sub table:
  [0] part count, [1 + hero] the part each hero gets (8 heroes), then 8 bytes per part: u16 offset of the LZ part,
  6 bytes always 0 (the region uses +4, below).
- Part: u16 paths, scripts, flags, tail offsets; groups from +8 (u8 count, u8 record lengths, records).
  The flags halfword goes to 0x03003230; bit 0 = part 0 is used (set in every level checked).
- Loader 0x0800C044(blob) (called only at 0x08031A34): clears 0x2C00 bytes at [0x0300324C], unpacks part 0 and the
  hero's part into the layer A metatile buffer ([0x03005F8C], scratch), then builds in [0x0300324C]: the entries,
  the group table [0x03003234], the paths [0x03003244] and the scripts [0x03003248]. **Runtime numbering:** group 0
  = part 0's first group, group g = the part's group g-1; script 0 = part 0's first script, script s = the part's
  script s-1; paths = all of part 0's, then the part's. A runtime record is 8 bytes longer (live object, state; they
  start at 0 because of the clear).
- Tables: u16 count, u16 offsets from the table. A script is commands `u32 op` + args, length 0x08058210[op] (op 0
  ends it); 0x0800C4E0(s) runs one through the handler table 0x08050838. Scripts are never written to.
- Level start (0x08031B38): 0x0800C0EC(0) spawns group 0, 0x0800C4E0(0) runs script 0, then group 1 / script 1 when
  the flags bit 0 is set. 0x0800C4AC(group, script) does both, skipping 0, and 1 when that bit is set.
- The story variant 0x03003240 (what the sub table's "part each hero gets" is indexed by; set from 0x080507C2 at a
  chapter's start, and by op 15, `u8 value [4]`): a merged level's op 15 changes it for the region's next load, as the
  level did in the game (Tower Base sets 2 for Aragorn's line). Tower Base's start holds the hero ~150 frames (2.5 s).
- 3 level variables at 0x0300322C (op 62 compares, op 63 sets), cleared at load.

## References (what the renumbering rewrites)
Script ops, offsets from the command start: obj = (group, item), gs = (group, script).
1, 2, 3, 4, 13, 16, 35, 36, 37, 39, 41, 42, 43: obj [4] · 5: text u16 [4], gs [6] · 12: timer u16 [4], gs [6] ·
18: obj [4], gs [6] · 19: level change, level [4], entry [5] · 21: gs [8] · 28: story slides + level change [4] ·
30: obj [4], obj [6] · 31: obj [4], gs [6], path [8] · 32: xy [4], obj [8] · 33: xy [4], obj [8], gs [10] ·
34: obj [4], path [10] · 48-51: group [4] (51 switches a group off) · 52: counter [4] (0 = the story variant 0x03003240;
the pointer table 0x082826F8), compared by [5] (0 <, 1 <=, 2 ==, 3 >=, 4 >) with the value [6], gs [7] if true, [9] if
false (handler 0x0801820C, decoded 2026-12-23) · 62: variable [4], gs [7] / [9] · 63: variable [4] · 68: gs [4] in a 2-player game,
else gs [6] · 24: xy [4] (a hero walks to it) · 38: obj [4] · 57: counter [4] (0x03003238 + n) compared with [5] by [6], gs [7]
if true, [9] if false. No references: 0, 6, 7, 9, 15, 22, 25, 26, 45, 58 / 59 (set / add to a counter), 67 (a sound).
Op n's handler is entry n of the table at 0x08050838 (Dunharrow 2026-12-05: checked against ops 5, 62, 63).
Records, (group, script) offsets by type: 02: 16, path 11 · 03 (door): script 12 · 04: 14 and 16, path 8 · 05
(trigger zone): 13 · 06: 14 · 07: 10 · 0A (pickup): 9 · 0B (enemy): 11 · 0C: 12 · 0D: 9 · 0E: 14 · 0F: 16, xy 8 ·
10: 14 · 12, 13: 8 · 14-17, 19, 1A, 1D, 21, 22: 10 · 25: 9. No references: 01, 08, 11, 26.
Paths: u32 point count, then 8-byte points (x u16, y u16, byte, ff ff ff), level pixels.

## How a region keeps them
- Each hero gets one region part per combination of the levels' own hero parts. The base level's records, paths and
  script coordinates move with its block (they did not before). Each merged level adds its runtime groups, paths
  and scripts, renumbered (`Renumber`): groups and scripts nothing can name or run are left out, identical scripts
  are kept once, its level variables get slots of their own, coordinates move with its block, and level changes into
  levels now walked to become a no-op (op 68 with (0, 0)). Records that must go (doors into walked levels, records off
  the land) are put off the map (8, 8), so item numbers stay.
- Rohan's seven levels need about 13.6 KB of tables and 5.5 KB of scripts; the game's buffer is 0x2C00.
  `ls_load` (bl at 0x08031A34) gives a region the second half of the layer B metatile buffer ([0x03005868] + 0x4000,
  0x4000 bytes) and the game's buffer back for other levels, then points [0x03003248] at the part's script table in
  ROM. A region's maps are read from ROM, so that buffer only gets its 4 header bytes, but the menus' VRAM save
  (0x08032168, 0xC000 bytes into the layer A buffer [0x03005F8C]) runs on into its first 0x3FF0 bytes (the first
  try at + 16 left black squares on the ground). The map buffers ([0x03005F5C], [0x030060C0]) are free too, but their
  headers are read again by later metatile loads, and each is only 0x2800 bytes.
- The part's sub entry +4 holds a ROM block: +0 script table address, +4 n, then n starts (u16 x0, y0, x1, y1, then
  (group, script) for the level's part 0 and for its own start). `ls_frame` (in place of bm_frame's bl at
  0x08031ED4) starts each merged level the first time either hero stands in its block: 0x0800C4AC twice. So a level's
  enemies and scripted fights appear as in the original game when you get there, and the 256-object pool is not
  filled at load (v300 Edoras had 230 live objects and no free ones).
- Op 26 (a level's screen effect object, 0x0801CCE0(2) kept at 0x03003BB0) puts its pictures in the tile slots the
  region's ground uses: Edoras Fields' gave black squares all over the ground. A merged level's op 26 becomes the no-op.
- EWRAM 0x0203FF90 started bits, 0x0203FF94 the level's block (0 = none), 0x0203FF98 the game's buffer address.
- A door marker (0x12, (group, script) 0) within 64 px of a door that goes is put off the map with it, from any group
  of the level (v302: Flooded Field's and four Rohan levels' markers sat in another group than their door and stayed as
  stray door arrows).
- Isengard (v302) uses the same path: levels 51 (base), 55 (Tower Base), 50 (Campsite). PACK.json `off_map_types`
  (Tower Base's own campfire goes), `entries_from` (Tower Base's north entry stays entry 1), `campfire_first` (entry
  order as before) and `borrow_doors` (the tower 57 and tunnel 54 doors stay open to every hero; in the game each was in
  one hero part). Gandalf's and Legolas's Tower Base scene ends in a level change to the Campsite, which is now walked,
  so it becomes the no-op. The Campsite's way out (groups 1-4, a door each) is chosen by its script from the story variant;
  before v302 all four doors were live at once in group 0.
- New ROM code needs an engine regen (recomp/link/one/regen.sh runs `levelscripts.py --funcs`).
