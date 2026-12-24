# Findings: how the game is built

ROM: 16 MB, game code `BLRE`, maker `69` (Electronic Arts), developed by Griptonite (Amaze
Entertainment). Save type EEPROM (`EEPROM_V122`). SHA-1 of the copy we studied:
`ec3d126d37ea6e2ad7030d8a99cf87c6e46c03fd`.

Addresses below are ROM file offsets unless they start with `0x02` (EWRAM), `0x03` (IWRAM)
or `0x08` (ROM as the CPU sees it).

## Game structure

- Title menu: New Game, Load Game, Multiplayer, Options, GCN Link, Bonus Maps.
- Heroes in the text: Frodo, Legolas, Aragorn, Gandalf, Gimli, Sam (plus a seventh slot).
  At New Game, Legolas, Aragorn and Gandalf can be picked.
- It is a Diablo-style action RPG: Experience, Attribute Points, Skill Points, items with
  affixes (for example "+5 Courage", "Gemfinder"), rune carving, gems, shops.
- Attributes: Strength, Accuracy, Health, Defense, Courage.

## Text

- All text is Huffman-compressed. The language table at `0x289A10` points to 5 banks
  (English, French, German, Italian, Spanish). English bank starts at `0x7500C`.
- Each bank holds 2,021 strings. Decoder: `0x080299A0`. Format is documented in
  `tools/text.py`, which dumps everything.
- Editing text: re-encode the strings (new Huffman tree if new characters are needed),
  write the new bank to free space and point the language table at it. Free space inside
  the 16 MB ROM is small (about 13 KB at `0xFFCB89`), so new text goes in the expanded area
  (see below). We're keeping English only, so the 4 other language banks (~170 KB from
  `0x7EE28`) are also free to reuse once every language entry points at English.

## 32 MB expansion

- `tools/expand.py` pads the ROM to 32 MB with `0xFF`. New space: ROM offsets
  `0x1000000`–`0x1FFFFFF`, CPU addresses `0x09000000`–`0x09FFFFFF`.
- Tested in mGBA: boots, saves to a slot ("Game saved successfully"), and after a reset the
  save shows up in Load Game.
- Caveat: the save code (`0x0804DDEC` and its callers, which build the address with
  `movs rX, #0xD0; lsls rX, #0x14`) talks to EEPROM at `0x0D000000`. Real 32 MB carts only
  answer at `0x0DFFFF00`+, so flash carts and some emulators may not save until those call
  sites are patched. mGBA is fine.
- IPS can't address past 16 MB, so expanded mods are shared as BPS (`tools/bps.py`).

## Heroes and stats

- Player data lives in IWRAM at `0x03003C00`, one block of `0x1AC` bytes per player,
  indexed by player number. Base attributes are u16 values at offsets `+0x2A` to `+0x32`;
  `+0x2A` is Courage (confirmed). The game copies them to `+0xC6..+0xCE` and derives Hit
  Points and Spirit Points from them (`0x08025F74`).
- New Game starting attributes are hard-coded as `movs` immediates, one case per hero,
  around `0x25DAC`–`0x25EB0`. Aragorn's Courage byte is at `0x25DFA` (20).
  **Test mod:** setting it to 50 gave Courage 50, Hit Points 131 → 161 and Spirit Points
  102 → 222 on the character screen.
- Next: label every hero case and attribute, then find skill and item tables (their names
  are text IDs ~330–400 and the item list from ~576).

## Multiplayer

- Menu: Multi-Player → Trade or Play. Text only ever mentions "Player 1" and "Player 2",
  and Samwise unlocks through multiplayer.
- The link code (`0x08046400`–`0x08046C00`) uses the serial port in multi-player mode and
  polls all 4 hardware slots (`SIOMULTI0`–`3`), which is the normal library behaviour.
- Player data is already an array indexed by player number, which is the friendliest
  case for adding players. Still unknown: how many slots the arrays, sprite budget and
  sync code assume. That decides whether 4 players is possible (6 is not: the link cable
  tops out at 4).
- Next: run two emulator instances linked together to watch a real 2-player session.

## Tools

- `tools/run.c`: headless mGBA runner. Script commands: `<frames> <keys>`, `shot`, `ram`,
  `save`, `load`, `watch <addr> [span]` (prints the code address of every write).
- `tools/text.py`: text dumper.
- `tools/stats.py`: starting attribute editor (only verified entries).
- `tools/heroes.py`: all-heroes stat editor. 0x08025D6C(heroId, player) sets starting
  attributes via a jump table at 0x25D8C (ids 0 Frodo, 1 Legolas, 2 Aragorn, 3 Gandalf,
  4 Eowyn, 5 Gimli, 6 Sam, 7 Smeagol); every case resumes at 0x08025EB2. The tool expands
  to 32 MB, replaces the function start with a jump to a hook at 0x09000000, and the hook
  reads a table at ROM 0x1000100 (8 heroes x 16 bytes, u16 courage, defense, health,
  accuracy, strength). Struct offsets: courage +0x2A, defense +0x2C, health +0x2E,
  accuracy +0x30, strength +0x32. Verified in game for Aragorn and Legolas.
- `tools/ips.py`: make and apply IPS patches (16 MB only).
- `tools/bps.py`: make and apply BPS patches (any size).
- `tools/expand.py`: grow the ROM to 32 MB.

## Game states and frame rate

- State machine: setState(n) at 0x08033154 (and 0x08033170 with two args) writes n|0x80
  to 0x030041F0; the main loop applies it next frame. Seen states: 0x12 language select,
  2 copyright, 3 New Line/EA logos, 5 title, 8 main menu, 7 story cutscene slide, 1 gameplay.
- Boot: 0x080330E8 starts 0x12 on a fresh save, 2 when the save already has a language.
  `tools/quickboot.py` sends both routes to 5 (title), skipping copyright and logos.
- Story cutscenes: sequencer at 0x08045E78 re-enters state 7 per slide, then state 1.
  New game from the menu starts it at 0x080142BC (movs r0,#7).
- Frame rate: the main loop at 0x080315F6 runs one game tick every 2 vblanks (30 fps,
  movs r0,#2 at 0x080315EE). Changing it to 1 runs game logic twice as fast (text and
  movement speed up), so true 60 fps would need every speed and timer halved.

## Skills

- Active skills: per-hero tables of 6 skills x 6 bytes (hero order Frodo, Legolas, Aragorn,
  Gandalf, Eowyn, Gimli, Sam, Smeagol at 0x28758E, 0x2875FA, 0x28761E, 0x287642, 0x287666,
  0x28768A, 0x2875B2, 0x2875D6). Byte n = hero level needed for skill level n+1, 255 = never.
  Verified: Aragorn King's Command set to 1 shows "(level 1)" on the skill screen at level 1.
- Skill levels live in the player struct at +0x16A (signed byte per skill); hero id at +0x19F.
- Skill description text id = u16 table 0x082874A4[hero] + skill; passives = 0x1E3 + id.
- Skills page (state 0x0F, key handler 0x080416B4): A buys (0x08041F78), SELECT sets the B skill, GBA L (0x200) goes to the Backpack, R (0x100) to Stats, B/START close. Panel 0x030041C0 (1 actives, 2 passives), cursor 0x030041B8, passive id per cursor at 0x03006A10.
- Skill points: player + 0x19E. Hero level - 1: player + 0x19C. Each skill level costs 1 point.
- Actives: bought level + 0x16A + i, level in use + 0x170 + i (0x08045138 adds to both). New heroes get Herbal Healing (i = 5) at 1 for free; its unlock row is all 255, so it never goes higher.
- Passives: the hero's 9 ids at [player + 0x18]; bought level + 0x158 + slot, level in use + 0x161 + slot. Passive table 0x0806E3D4, 40 bytes per id: up to 3 bonuses of (type byte + 5 u16 per level), max level at +0x26. 0x0804539C(p, slot, +1/-1) adds or removes one level's bonuses. Loading a game copies bought -> in use and reapplies all bonuses (0x08042B6C).
- Keys per player (updated each game tick): new presses 0x03004080, held 0x03004088, new presses for menus 0x03004094 (+2 per player).
- `tools/skillrefund.py`: L + SELECT on the Skills page takes one bought level back and returns its point (passive bonuses removed, Herbal Healing's free level kept). In link play it sends the game's own skill message (0x21 / 0x22) with bit 7 set in the first byte and wraps those two cases, so both GBAs apply it. Tested single player (stats restored byte for byte, save and load) and with tools/link2 (both players refunding, both GBAs agree).
- Unmodified-game quirk seen while testing: after buying an active skill, saving and loading adds 1 melee and missile armor (Sweep 1: armor 2 -> 3). Not caused by the refund patch.

## Menus and input

- Game state byte at 0x030041B0 is 0x0A in the in-game Backpack/Skills/Stats menu, 5 on the title menu, 1 in gameplay.
- Menus move the cursor one step per fresh d-pad press (a 1-frame press is enough, holding does not repeat). With two directions held, the horizontal one wins.
- Boot copies code from ROM 0xCD5C to IWRAM 0x03002D30 (0x4DC bytes) and from ROM 0xE208 to 0x03002C30; the Play Room uses these to find IWRAM inside the emulator's memory.

## Reflections (flicker)

- Each OAM buffer (0x03004340, 0x03004B80) is two 1 KB images. Image 0 has every sprite plus the reflections (vflip, priority 3, drawn under BG2 water, which alpha-blends over OBJ: BLDCNT 0x1044, BLDALPHA 0x0808). Image 1 is image 0 minus the reflections.
- The vblank handler flips 0x03001F18 each frame and DMAs image (toggle), so reflections show on every other frame. `tools/noflicker.py` always picks image 0. In a 60-sample random walk of level 1, image 1 never had a sprite that image 0 lacked.

## Story cutscenes, dialogue, unlocks

- Story slides: table 0x0806F68C, 0x2C bytes per slide (+0x22 text id, +0x24 level arg, +0x25 type 4 first / 5 middle / 6 last, +0x26 next slide). Each slide is game state 7; after the last one the sequencer (0x08045E78) calls setState2(1, last.+0x24, [0x030041BC]). `tools/nocutscenes.py` hooks state 7's enter (0x0804587E) and queues that call straight away. Hook code lives in the freed Spanish text bank (0x9E400), so the patch also points every language at English. Special cases: slides 0x14 and 0x19 are single mid-level slides (the update at 0x08045C30 marks them last), and slides above 0x39 are the endings (0x3A is swapped per hero for 0x3C-0x44, plus 0x46); after an ending the game goes to the credits (setState(0x19), 0x08045B0A) and then the save screen, so the hook does the same. An earlier version sent endings back into a level.
- In-level dialogue: everything opens through 0x0801AD9C(textId), which switches to game state 0x11 until A. Script command 0x08018454 has a multiplayer path that skips the box and runs the follow-up (0x0800C4AC). `tools/nodialogue.py` makes 0x0801AD9C return and always takes the multiplayer path.
- Heroes: the select screen is a fixed ring of 6 (Frodo, Legolas, Aragorn, Gandalf, Eowyn, Gimli), all open from a fresh save. Sam (6) and Smeagol (7) have stats and skills but no select entry or description text.
- Bonus Maps: main menu item 5 goes to the slot screen in mode 4, then "Choose your path" (state 0x18). Path table 0x08050634 (0x1C bytes, unlock mask at +0x18: 0x10000000, 4, 8, 2) is checked against save progress bits at 0x0300581C (header template in ROM at 0x0806E0C4). `tools/unlockpaths.py` removes the four checks.
- Sam and Smeagol are the game's own unlockable heroes: a save slot's "Select Hero" picker (0x080308F4, used for Bonus Maps) cycles heroes 0-7 and skips Sam unless progress bit 0x1 and Smeagol unless bit 0x4000 is set. `tools/unlockheroes.py` removes both checks. Tested: Smeagol plays Moria from Bonus Maps.

## Save slot screen (Load Game / Save)

- Game state 9. State table at `0x0806C828` holds (init, update, draw) per state; state 9 is
  init `0x080305C4`, update `0x080306EC`, draw `0x08031368`. Substate at `0x030041C0`
  (0 list, 1/2 prompts, 3 result message), slot cursor at `0x030041BC`.
- New presses come from `0x03004094` (written by the input routine at `0x08029D00` from KEYINPUT).
  The update checks d-pad, then A (`0x08030970`), then R (`0x080313B8`, opens
  "Delete this saved game?"), then B/Select (`0x08030C00`).
- The prompt cursor starts on No; Yes erases the slot through `0x08030F08`.
- `tools/nodelete.py` removes the R call at `0x080307F0`, skips drawing the "Delete" word
  (bl at `0x08030CFA`) and moves the R button sprite (x set at `0x08031108`) off screen.
- Slot headers live at 0x03005630 + slot*0x70. Load is 0x08031490, save/erase is 0x08030F08(1/0); both store the slot in 0x03005834 ("last slot", used to place the cursor). Save mode is [0x030041B4] = 1 (pause menu) or 3 (after the credits).
- `tools/nodupe.py` blocks the Ranger Hollow dupe (save one game into several slots, empty each copy into the shared Hollow): a lock byte at 0x0203FFF0 (unused EWRAM) holds the session's slot, set on load or save, cleared by the title screen, and A on any other slot in save mode only plays the cancel sound.
- `tools/run`: in this libmgba build key bit 8 is L and bit 9 is R (the script names now match). Careful: the game sees the script's "R" as GBA L (0x200) and "L" as GBA R (0x100).
- Save slot pages (v122, tools/orcslots): PAGE at 0x0203F000; with page 2 every slot read/write goes to EWRAM 0x0203F010 (4 x 0x70) and its slot heads 0x0203F1D0, which the page keeps. R on the slot screen (0x080307F0, free since nodelete) or the page's Page button (FLIPREQ 0x0203F008) flips: read all headers, then redraw each slot's panel (0x08030DA0(slot, cursor)) and hero picture (0x080311E4(slot)). State 9 and 0x10 (pause menu) updates are wrapped (state table 0x0806C898, 0x0806C8EC) to take the page's flip and Undo requests.

## Items and equipment

- Hero inventory is 32-bit item words: bits 0-3 category (0xF = empty), bits 8-15 index, upper bits prefix/suffix. Equipment slots at hero + 0x3C (armor), + 0x40 (weapon), + 0x44 (shield), ... + 0x58; the backpack grid starts at hero + 0x5C.
- Category table at 0x08068F50, 0x28 bytes each (+0x20 pointer list, +0x24 count): 0 knives, 1 swords, 2 two-handed swords, 3 axes, 4 clubs, 5 staves, 6 bows, 7 arrows, 8 armor, 9 shields, 10 amulets, 11 capes, 12 gloves, 13 wrappings, 14 uniques. Base item entries are 12 bytes (name text id, then (stat, value) pairs, 0x5A = none).
- Correction: in the item word, bits 0-3 are the category and bits 8-15 the index (so `tools/run` peek shows a halfword like `04fd` = category 13, item 4, Boots). Equipment slots, in order from hero + 0x3C: body armor, weapon, shield, helmet, cape, gloves, footwear (+0x54), amulet.
- Each category's +0x20 list holds 8 bytes per item. Bits 26-31 of the first word are the heroes who may equip it (26 Frodo, 27 Legolas, 28 Aragorn, 29 Gandalf, 30 Eowyn, 31 Gimli); bits 18-25 pick the slot (18 body, 19 main hand, 20 off hand, 21 helmet, 22 cape, 23 gloves, 24 footwear, 25 amulet). The equip menu checks level first ("not high enough level"), then this mask ("This hero cannot equip this item!"). Frodo is left out of all footwear (category 13) and the six heaviest armors (category 8, items 18-23). `tools/frodogear.py` adds him; his Backpack screen then shows a footwear box at the bottom left, and the item's stats apply (Boots: Melee Armor at hero + 0xBE 4 -> 8). Tested in the core with Jordan's save.
- Equip/unequip apply stat deltas through 0x0802DDC4(category, stat, hero, delta); max melee damage is hero + 0xA4. `tools/nostack.py` fixes the half-delta special case for two-handed swords that let damage stack.

## Ground pickups (gems)

- Items on the ground are entities with update 0x0802F130 (+0x14) and touch callback 0x0802F580 (+0x18). Item type byte at +0x60 (name = text 568 + type: 13 A Gem, 14 A Pile of Gems, 15 Fruit, 16 Mushrooms, 17/18 Kingsfoil, ...), item word at +0x88, state +0x63 (1 = taken), lifetime +0x84 (1800 ticks), spawn delay +0xF0.
- The update sets item + 0x8C + player when that player's hero is within 15 pixels and no other item holds the player's HUD label (0x03003F70 + 0x7C * player + 0x70). The IWRAM collision loop calls the touch callback while hero and item overlap (r0 = item, r1 = hero); it picks up only on a fresh R press (0x03004080 + 2 * player, bit 0x100) with that flag set. Gems add byte1 + byte2 + byte3 of the item word to player + 0x184 (u16).
- `tools/autogems.py` (Jordan, 2026-11-06): gems are taken on touch, no R. Hook at 0x0802F59E calls 0x0809EC80, which for types 13/14 only checks that the toucher is the player's own hero ([0x03003C00 + 0x1AC * player]); other items keep the R + label rule. Tested: walking onto a gem and a pile (1 + 7) gave 8 gems with no buttons; the unpatched game gave 0 until R; herbs still need R.

## Orc Head slots (Backpack screen, state 0x0A)

- State table at 0x0806C828, 12 bytes per state (enter, update, exit). Backpack: enter 0x0802A4DC, update 0x0802A798, exit 0x0802E874. UI struct pointer at [0x03001FE0]: cursor byte +0x62 (0-7 equipment, 8-15 backpack grid, 16-19 top icons), cursor sprite position +0xAC / +0xB0 (x << 16, y << 16), position table 0x08062AA4 (8 bytes per cursor). Substate [0x030041C0]: 0 idle, 1 item menu, 2 closing it, 4 Carve Rune, 6 Move Item.
- D-pad movement is 0x0802C928; every substate-0 path ends at 0x0802CC60 with the new cursor in r4, then 0x0802E600(cursor) sets the cursor picture and 0x0802CFFC(cursor) draws the description. A in substate 0 is handled from 0x0802A840; cursors above 15 already give the "can't" sound (0x0802AB9C, sound 5).
- Item pictures in the grid are sprite objects: 0x0802E1E0(slot) makes one, 0x0802C08C(slot, player) removes an item and its picture (discard). The game adds OAM entries through 0x08036540(index, attrs) with the count at 0x03004220 and hides the rest in 0x080366A4.
- Text is on BG1 (screenblock 0x1E, written straight to VRAM): drawText 0x0801D6D0(tile, x, y, width, string, 0) returns the next free tile, 0x08012660(1, 15, 10, 15, 10, 0) clears the description box, 0x0801D5C0(0, color, 0) sets the color. Strings are plain bytes. Item box frames are BG0 (screenblock 0x1F) tiles; the grid rows are tile rows 4-6 and 7-9, columns 15-29.
- Keepsakes ("Keep in backpack to use", list word bit 16) add their stats from the backpack through 0x0802DB90(item, slot, player, remove); its keepsake path (0x0802DBE0) skips heroes whose id byte (+0x19F) is 7 (Smeagol) and checks the hero mask and level. 0x0802ACE8 (pick up) and 0x0802C08C (drop) call it. Loading a game and levelling up reset the attributes (0x08025F74) and add every item again (0x0802AC24, called at 0x08026014).
- Save slot header (0x70 bytes, packer 0x0803C6CC, unpacker 0x0803C294, also used for the other player's hero in link play): running both in Unicorn with every input bit set shows bits 5-7 of byte 0x4B are never written or read; everything else is used.
- `tools/orcslots.py` (Jordan, 2026-11-08): 4 slots under the grid, one Orc Head (unique item 23, word 0xFFFF17FE) each, +1 Courage per head only from there. Count per player at EWRAM 0x0203FFE0 (saved in header 0x4B bits 5-7, cleared by the title screen); the backpack keepsake path returns "no bonus" for Orc Heads in slots 0-15 and our slots call it with slot 16; the text layer is shown from a copy (screenblock 0x1B) with rows 10-17 moved to 13-18 (one empty row dropped), except in Carve Rune. Text 418 (the Orc Head description) re-encoded at 0x9FE00. Code is C in tools/orcslots/, at 0x9F000. Slots are drawn dark red (grid box tiles shown with BG palette 6, a red copy of palette 2) with a faded Orc Head in empty ones (the same sprite in OBJ semi-transparent mode, blended 50/50 with BG0 by the screen's own BLDCNT 0x0148 / BLDALPHA 0x0808). OBJ palettes 8-15 belong to the 8 backpack item pictures (grid slot j uses palette j), so a separate faded palette is not possible there. Locked in 2-player games (A gives the "can't" sound); the saved count still applies there.
- Slots work like equipment slots (Jordan, 2026-11-08): an Orc Head's item menu Equip moves it into the next free slot ("All 4 Orc Head slots are full!" otherwise); A on a filled slot opens the equipment menu (Unequip, Discard; Discard asks "Are you sure?" unless Fast Discard is on); A on an empty slot gives the "can't" sound. Item menu: base 0x030041B0 (+8 Carve Rune row shown, +0xC choice = option id 0 Equip/Unequip, 1 Discard, 2 Carve Rune, 3 Move Item, 4 multiplayer; +0x10 substate; +0x14 Yes/No choice), option rows 0x03001FE8, option text 0x0802C5BC(option, choice) ("Unequip" when the cursor is 0-7), up/down in 0x0802C928 from 0x0802CCB4, A 0x0802C658, substate jump table 0x0802A81C (2 closes and redraws the description with 0x0802CFFC, 3 is "Are you sure?" whose Yes discards at 0x0802AA54, 8 shows a message until A or B). Hooks: bl at 0x0802A9D8 (menu A), 0x0802AA04 (description), 0x0802AA54 (discard); 0x0802CCC4 and 0x0802C5FC map cursors 20-23 to 0 so the menu moves and reads like an equipment slot's.

## Orc Head tiers (Jordan, 2026-11-08)

- Item text panel (v135, Jordan 2026-11-09): itemdesc_wrap and the Orc Head slot description copy each description to EWRAM 0x0203F520-0x0203F5FF (+0 count, +4 item, +8 name colour, +9 min level from 0x0802D2F8(item), +10 Backpack cursor from [0x03001FE0] + 0x62, +11 hero level too low, +12 name from 0x0802B064 with 0xDC as the game passes it (a width; a small number cuts the name to "..."), +0x38 text). The page shows it in Backpack state 10 when the cursor still matches, over the grid for worn gear (cursor 0-7) and over the worn gear otherwise.
- Item names: 0x0802B064(buf, item, maxlen) builds the name (callers 0x0802C4A2 backpack/shop description, 0x0802F2B4 ground label) and sets the label colour byte at 0x03003F70 + 0x7C * LOCAL_P + 0x78: 3 yellow (normal), 9 green (magic; 12 on the ground label in gameplay, state 1), 6 red (rare, set, unique). Unique items (category 14, index <= 25) take their name from the unique table and never use the prefix/suffix bytes, and the keepsake stat path ignores them too; the save keeps full item words. So an Orc Head's top 16 bits are free for its roll.
- Item description: 0x0802C47C(buf 0xC8, player, item, &x, &y, &tile) draws the name and "Min. Level" and returns the text drawn under it (0x0802CFFC draws it at y 0x68, width 0x76); callers 0x0802D206 (backpack), 0x0801E96E, 0x0801EB8A (shop).
- Stat names: TEXT(330 + stat). Stat routine 0x0802DDC4(slot, stat, player, signed byte delta). Ids: 17-21 attributes (Strength, Accuracy, Health, Defense, Courage), 22 Hit Points, 23 Spirit Points, 24 % Speed, 28 Spirit Points per hit, 29 Hit Points Regen, 30 Spirit Regen, 31 % Extra Gems, 32 % Extra Treasure, 40-42 Corruption/Fear/Poison resistance.
- Speed is already capped by the game: 0x08023804 uses min(100 + % Speed, 175). % Extra Treasure is read by enemy drops (0x0803A744) and chests (0x0802EF32); % Extra Gems by gem drops (0x0803AF52).
- Enemy drops: 0x0803A6E8(enemy): enemy + 0x61 type, + 0x65 killer; drop table 0x08057F78 (8 bytes per type, byte 0 is 45 for enemies that always drop, else 0; drop if rand(1,100) + it > 45); item roll 0x0803A77C(&item, player, find, type) (other callers 0x08014B9A, 0x0801E0BA, 0x0802EF3E, 0x080461B2) returns the ground kind (84 for an Orc Head); spawn 0x0802EFE8(x, y, kind, item, [sp] lifetime 0x708) with x/y from enemy + 0xAC/+ 0xB0. Random numbers: 0x0803A4BC(lo, hi) (kept in step between linked GBAs).
- Levels: [0x03004174] = level id L; its name is TEXT(0x88 + L) and its region 0x08037A74(L) (name TEXT(0x6B + R)). Black Gate is L 58 (region Ithilien), Cirith Ungol L 6-13, Pelennor Fields L 99-107 (Pelennor Beacon 90-92 and Pelennor Battle 93-98 are separate regions).
- Level select (v131, Jordan 2026-11-09): writing level L to 0x030041F8, 5 to 0x030041F4 and 0x81 to 0x030041F0 (pending state 1, uncommitted, as when a save loads) takes a 1-player game straight to L, from play or the pause menu. Mission start levels come from the multiplayer path tables at 0x08283030 (8 pointers to 5 entries of 4 bytes, level first): 51 32 88 2 25 / 109 32 125 93 99 / 51 113 128 97 69 / 79 117 6 27 18, then 82 (Moria), 121 (Amon Sul), 46 (Hornburg), 37 (Entwood). Region ranges are at 0x0806D20C (28 u16 pairs, read by 0x08037A74); with the text dump's numbering a level's name is TEXT(0x87 + L) and a region's TEXT(0x6A + R). In a 2-player game the same writes break the link ("Lost connection!"), so the page restarts both games from the saves and the link engine swaps the level in after the path screen (rotk_link_level).
- Saves: RAM save slot headers at 0x03005630 + 0x70 * slot; 0x0803CE24(src, slot) writes one to EEPROM (callers 0x08030F7C, 0x0803105E, 0x0803CC56), 0x0803CDE8(dst, slot) reads one (callers 0x0803CCDC, 0x0803CD14). Correction (v122): EEPROM blocks 0x32-0x3F are save slot 4 (slot k = blocks 8 + 14k, table 0x0806E104), not free space. The file header (blocks 0-7, RAM copy 0x030057F0: "ROTKGBA6", progress bits at +0x2C, checksum u16 at +0x3E so the 32 halfwords sum to 0) has bytes 8-0x2B unused (0xFF in the template 0x0806E0C4); 0x0803CD6C writes it when its checksum changed, 0x0803CE5C checks it at boot. Read all 4 slot headers: 0x0803CCBC (the save screen's init calls it every time it opens). Read/write blocks: 0x0803CF10 / 0x0803CF40(block, count, buf).
- Link messages: send 0x0803FDF0(type, w0, w1, w2) (case table 0x0803FE3C, index type - 1, copies up to 8 payload bytes into message + 4, then 0x0804006A queues it); receive dispatch 0x0803F610 (case table 0x0803F69C; r6 = message, r9 = sending player, r7 = 1 if from the other GBA; every GBA, the sender included, runs each message on the same frame). Types 1, 2, 4-9 and 0xB-0x12 are unused.
- Every gameplay frame: state 1 update 0x08031E44 calls 0x080391C4 at 0x08031ED0.
- `tools/orcslots.py` (v120): roll in the item word's top half (bits 15-14 tier, 13-12 difficulty table, 11-0 seed; tier 3 or table 3 = a head from before tiers). Slot heads per player at EWRAM 0x0203FF00, per save slot at 0x0203F280 (v122; saved XOR 0xC000 in the file header bytes 8 + 8k, all 0xFF = none). v120-v121 kept them in EEPROM blocks 0x32-0x34, the start of save slot 4, which broke slot 4 whenever another slot was saved, 2-player copies at 0x0203FF38, what is on each hero at 0x0203FE40. EWRAM 0x0203FE40-0x0203FF7F was checked unused (smooth60 uses 0x0203F600-0x0203FE3F).

## Frodo's crossbows (v125)

- Skill table entries are 40 bytes: +0 handler, +4 Spirit cost, +8 6 halfwords (value at level 0, then per level), +0x14 6 more. 0x08043764(player, skill, table, level) adds them up; skill k's level is hero data + 0x170 + k. Frodo is hero id 0 (Legolas 1); his table is 0x0806E94C. Snare's handler 0x080455C1 makes the trap object (attack id 0x5D, update 0x080456D9, touch 0x08016959, anim set 0x08287DD0, OBJ palette 3, owner + 0x9A trap count, checked at 0x0804367E against the second table). The trap's spot is the action point of Frodo's current frame (0x0800103C), which idle frames don't have.
- Damage without the hero's attack roll: 0x08010380(hero object, target, damage) adds hero data + 0x136, subtracts the target type's armor byte (0x08057518 + type * 20 + 0xC) and takes it off HP (+ 0x5A). Knife Toss (touch 0x080169B5, damage at + 0x88) and Snare use it.
- Arrows: 0x080337C8(owner, angle, 1) makes one (angle 0-31, 0 up, clockwise; 0x080329B4(dx, dy) gives it). For a hero it takes the worn quiver's arrow type from hero data + 0x44 (+ 0x93 on the arrow) and adds a trail (0x08026E88) from the arrow or the weapon's affixes. Positions: x at + 0xA4 / 0xAC / 0xCC, y at + 0xA8 / 0xB0 / 0xD0 (16.16). The arrow's own touch (0x08015425) is the hero's normal attack (0x0800F168).
- Objects: one list at 0x03002420 (next pointer at + 0). Awake foes have + 0xE8 & 0x801000 == 0x1000 and + 0xE8 & 0x10040400.
- Hero stats are halfwords at hero data + 0xA4 + 2 * stat (0 Melee, 1 Impaling, 2 Fire, 3 Poison Damage, 5 Damage, 47 Extra Projectiles, 50 Armor Piercing); an item's stats go on and off with 0x0802DB90(item, slot, player, remove).
- Anim sets: {tiles, frames, palette or 0, byte}. Frames: + 0xC u16 offsets (from + 0xC) per anim; each record is flags (0x20 LZ77, 0x40 the game's own packing, 0 raw) | part count, 0, width, height, u16 tile offset, u16 bytes, a 6-byte hitbox, then 4 bytes per OAM part. 0x08049B34 uploads a frame's tiles to VRAM. OBJ palette 3 is the same in every level.
- `tools/orcslots/crossbow.c`: Frodo's skill 1 handler calls Snare's for the object, then gives it our update and picture (8 directions, `xbgfx.c`). Crossbows per player at EWRAM 0x0203F360 (0x0203F360-0x0203F3FF).

## Frodo's skill rework (v126)

- Frodo's skills (table 0x0806E94C): 0 Knife Toss 0x080203BD (cost 25, damage 8 + 1 / level, now flat 8), 1 Snare (now Crossbow), 2 Galadriel's Cloak 0x08044D41 (cost 40; now Quick Drop), 3 One Ring 0x080204A5, 4 Ring's Persuasion 0x0802070D. Descriptions are texts 517-521; the skill's name is the text before " (Level".
- Knife Toss: the handler returns the knife (spawner 0x08043D74: + 0x8C angle, + 0xF8 facing = 0x0806F129[angle], velocity + 0xB4 / + 0xB8 = 0x0803288C(0x082821D0[angle * 8] / [+ 4], 0x48000), picture 0x08000D58(obj, 0x0806F2DC, 1, 0x08050418[facing]), facings above 4 flip with + 0xDF bit 0x10; + 0x8A / 0x8B hold the spawner's picture and auto-aim bytes). Update 0x08020471 (flight time + 0x50 via 0x08045584), touch 0x080169B5.
- The game's collision pass (IWRAM 0x03002F54-0x03003148) touches a knife against one foe only; a bounced knife never touched a second one, so `knife.c` homes it in and hits on its own (within 8 px).
- Stun: 0x08008A6C(obj, ticks) (+ 0x69 bit 0x80, state 0x12 / 0x1A then 5 / 0x1A for the time); King's Command style stars 0x0801C33C(hero, foe, ticks, 0xC, 8, 0, 8). + 0xE8 bit 0x4000 = can't be stunned.
- Ring's Persuasion charms with 0x080089AC(foe, ticks): + 0x69 |= 0x40 (cleared when it wears off), state 0x12 / 0x20, + 0xE8 |= 0x840204 (0x800000 = on Frodo's side).
- Can-cast check 0x08043484(player, skill), called at 0x08023896, 0x080293EE, 0x080431F6 (B), 0x080433E0 (quick skills: L + A / B / R use the skill numbers at hero data + 0x191 + n). Skills page buy: 0x080422F0(player, skill) = hero level needed (-1 = never), called by A at 0x08041FBA.
- Skill icons (Skills page, BG2, palette 4): per hero a pointer table (Frodo 0x0828773C, one per skill) to records of a 4-byte header + 12 raw 4bpp tiles (32 x 24, 4 x 3 tiles; the level pips under them are drawn separately). Frodo's Snare icon is at 0x785DB0, Galadriel's Cloak at 0x785F34; Sam has his own copies (0x7866C8, 0x78684C). `tools/orcslots/skillicons.py` (v127) draws crossbows into them.
- Sounds (v128, Jordan 2026-11-09: "traps should just make the bow shoot noise"): a crossbow plays Legolas's bow shot (sound 0x40, called at 0x08024892) once per volley and nothing else. Its bolts had played the arrow hit sounds through 0x08046FA0(sound, handle) with the handle kept in the bolt (+0x8E), and the break played sound 7; both are gone. The Snare handler's set-trap sound (0x6F) is muted by clearing the SFX bit (0x03005820 bit 2, which 0x08046EEC checks) around the call. Jordan reported all audio stopping (2026-11-09); the cause is not proven, these were the crossbow's only sound calls.
- Facing (v130, Jordan 2026-11-09: "the crossbow spins in a circle really fast"): the game's anim stepper 0x080022E4 (called for every object after its update) counts object + 0x20 down and then moves the frame at + 0x23 on, wrapping at the frames header's count (+ 6). Our 8 facings are 8 frames of one anim, so the crossbow cycled through them. At + 0x20 = 0 the stepper returns before it compares the shown frame (+ 0x22) with + 0x23 and uploads the new picture (0x080003A8), so the crossbow never turned (v131). v132: xb_new and xb_update set + 0x20 to 0xFF, so the stepper only counts down, shows the facing fire() picks with 0x08000DE8, and never moves on by itself.
- Skill entry + 0x21 bit 1 (Galadriel's Cloak only): the handler sets the hero's state itself; without it the cast state (0x35) calls the handler again every tick. Quick Drop clears it (0x6E9BD).
- Solo Wide engine: gp_hook (0x08031ED0) never ran there in tests, so Quick Drop's cooldown uses the game's tick counter 0x030041A4 (incremented by the gameplay update 0x08033000) instead.
- `tools/orcslots/knife.c` (knives in flight at EWRAM 0x0203F400-0x0203F4FF) and Quick Drop in `crossbow.c` (cooldown ticks per player at 0x0203F500, counted down by gp_hook).

## Free space map (Spanish text bank, English only)

- 0x9E400-0x9E46F: story-cutscene hook (tools/nocutscenes.py).
- 0x9E880-0x9E8D5 dialogue allow hooks, 0x9E900-0x9E90F allow bitmap (tools/sidequestdialogue.py).
- 0x9E940-0x9E963: level-setup flag hooks (tools/fastloads.py).
- 0x9E600-0x9E68B: hero stats routine, 0x9E6E0 marker, 0x9E700-0x9E77F hero table (tools/heroes.py).
  The hero hook used to live in the 32 MB expansion; it moved here so the modded game stays 16 MB
  (half the memory on phones, and saves use the normal EEPROM address on any emulator).
- 0x9E800-0x9E80B: Options label helper (tools/nolanguage.py).
- 0x9EC80-0x9ECCF: gem auto pickup (tools/autogems.py).
- 0x9E820-0x9E877: save slot lock (tools/nodupe.py).
- 0x9EA00-0x9EC47: skill point refund (tools/skillrefund.py).
- 0x89400-0x8946F: Frodo's Crossbow skill text (tools/orcslots.py, v125); the Orc Head code before it now runs to about 0x83E00.
- 0x93000-0x933FF: save on exit (tools/autosave, Play Room v278, put in by the page). EWRAM 0x0203F3E0-0x0203F3E5 are its bytes.
- 0x9F000-0x9FFFF: free again (the Orc Head code moved to the French bank in v120). 0x7F000-0x844EB: Orc Head slots and tiers code (v126; Frodo's skill code included), picture and palettes (tools/orcslots.py); the French bank runs to 0x89863. The "Spanish" bank the tools use is really the Italian one (language table 0x289A10: En 0x7500C, Fr 0x7EE28, De 0x89864, Es 0x93C6C, It 0x9E330); French, German and Spanish are free as well.

## Arrows and quivers (Jordan, 2026-11-08)

- Arrows are category 7 items worn in the off-hand slot (hero + 0x44); the count is item byte 2 (the item roll at 0x0803AB34 gives 10-40), bits 4-7 are the rune like other items (all 15 values are real runes) and byte 3 is 0xFF (anything else reads as a set item). The name builder 0x0802B064 adds ": N arrows" for category 7. Text ids are one higher than the line numbers in `text-dumps` (TEXT(0x146) is "arrows").
- A shot calls 0x0802C410(player) (bl sites 0x080249A2, 0x08024A0C, 0x08024BEE, 0x08044AE0, each only when hero + 0x18C has flag 0x400, set by the stat routine when arrows are worn): count - 1; at 0 it clears flags 0x400 and 0x20 and deletes the quiver (0x0802C08C(2, player)); otherwise it shows the HUD count (0x03003F70 + 0x7C * player + 0x70 |= 0x4000, + 0x79 = 0x14). The HUD circle shows the worn count.
- Picking up arrows (0x0802AE68, called from pickup 0x0802ACE8) adds them to the worn quiver and then to matching backpack stacks, up to 99, if 0x0802EB08(a, b) says they match (category 7, same word apart from the count, count <= 98).
- The game logic runs 30 ticks a second (the gameplay frame 0x080391C4 runs every other refresh).
- Regenerating quivers (`tools/orcslots.py`, v121): 3% of rolled arrows (genitem_wrap). Off the hero they are written with byte 2 = 0x80 | max (full, since they refill in the pack too); worn, byte 2 is the live count and the max is EWRAM 0x0203FE80 + player. The save-slot packer (also used for the hero sent to the other GBA) writes the worn one in the pack form (header + 8 is the off-hand word), so a loaded or joined game starts with it full on both GBAs. There is no link message for it. In v121 the 2-player Wide engine also crashed when the Orc Head message's bonuses were put on inside the receive handler (an interpreted call into the hook code that ended at the SWI vector; the same code worked at its v120 addresses), so recv_c only stores the heads and the next gameplay frame (gp_hook) puts them on, on both GBAs. The gameplay frame refills 1 arrow every 30 ticks after the last shot and sets or clears flag 0x400; the 4 shot calls go to arrow_wrap (stops at 0, keeps the quiver); the 2 match checks go to same_wrap (never a regenerating quiver). Taking one off and on again keeps what it was missing, less what it refilled in play since.
- Arrow slots (`tools/orcslots.py`, v123, Jordan 2026-11-08): Legolas (hero id 1 at hero + 0x19F) gets 2 arrow-only slots under the Orc Head slots (cursor values 24, 25; arrow words at EWRAM 0x0203F2A0 + 8 * player, anything that isn't an arrow word reads as empty). Picking up (0x0802ACE8 calls 0x0802AE68 for arrows, bl at 0x0802AD0E -> apick_wrap): no worn quiver -> the game puts them on; a matching worn quiver -> the game merges (worn, then backpack stacks); otherwise a matching arrow slot (up to 99), then an empty arrow slot, then the game's backpack path. The page's L (ACYC 0x0203F313, read by gp_hook) rotates worn -> slots with the game's item stat routine 0x0802DB90(item, slot, player, remove) and weapon flags 0x0802D8E0(player); verified the hero's stats come back byte for byte after a full turn. Off in 2-player games. Drawn as OBJ: box tiles 940-955 (palette 2, a grid cell recoloured blue), arrow pictures 960-983 (palettes 4/5; the 10 arrow pictures were captured from the Backpack in mGBA without their frame lines), faded quiver 984-995 (palette 6, the Backpack's blue quiver icon blended with the box colour). OBJ palettes 0, 2, 4-6 are unused on the Backpack screen and the game reloads all OBJ palettes when it goes back to play; OBJ tiles above ~230 are free there. Legolas's item text moves to the bottom of the left side (rows 14-18) because the arrow row takes rows 13-15.
- 64 Kbit save chip (`tools/orcslots.py` BYTES, v124, Jordan 2026-11-08 "Yes bigger save file"): the game sets up the GBA EEPROM library once per access in 0x0803CF78, which calls the library's type setter 0x0804DC74 with 4 (4 Kbit, 64 blocks; table 0x08281FB8) or 0x40 (64 Kbit, 1024 blocks; table 0x08281FC4: size 0x2000, 14 address bits). Changing `movs r0, #4` at 0x0803CF8E to `#0x40` is enough: the game's own blocks (0-63) stay where they are, and an old 512-byte save reads as the first 64 blocks (mGBA grows the .sav to 8 KB, gbarecomp's EEPROM switches size on the first 17-bit request and keeps the bytes). Blocks 64-132 now hold what didn't fit: 64 marker "LOTRXT01" (stored reversed per block like all EEPROM data), 65-120 save page 2 (PBUF), 121-124 its slot heads (PHEAD), 125-132 the arrow slots per page and save slot (AKEEP, block 125 + 4 page + slot). XSTATE 0x0203F314: 1 = read from the save file, 2 = old save; the page then puts its stored copies in and sets XREQ 0x0203F315 to write them. The Wide engines need the constant changed in the generated C++ too (genpatch.py IMM).
- Arrow slots in 2-player games (v124): item pickups run in the item object update (0x0802F380 -> 0x0802ACE8) on every GBA for every player, so apick_wrap gives the same result on both GBAs once both have the same slots. Each GBA sends its player's 2 slot words once as link message 6 (send case 0x0803FE50 -> send4, receive case 0x0803F6B4 -> recv6); ALV 0x0203F340 + player = 1 once in. Quiver change: each GBA only has its own player's held keys (0x03004088 + 2 * player; the other player's stay 0), so the local GBA's gp_hook watches its player's GBA L and sends link message 7 (send 0x0803FE54 -> send4, receive 0x0803F6B8 -> recv7) when it flicks (changes twice within 8 ticks with no A, B or R in between); both GBAs change quivers when the message comes in. The page holds GBA L all the time in play for its Quick Skills, so a plain tap test doesn't work; the page's L button lets go of L (or presses it) for 110 ms instead, and the P2 bot presses L for 6 frames. The arrow slot menu (Unequip/Discard) stays locked in 2-player games (it would change only one GBA).
- Arrow slot saves: the EEPROM is full, so each save slot's 2 words go to AKEEP (0x0203F2D0, [page][slot][2], 64 bytes; AGEN 0x0203F310 counts writes, AREADY 0x0203F312 says the page put its stored copy in) through pack_c/unpack_c (ASAVED 0x0203F2B0, like SAVED) and save_wrap/load_wrap. The page keeps AKEEP in localStorage "rotk-arrows" and the account doc save-rotk-modded-arrows. Slot Undo puts the slot's arrows back too (UBUF + 0x78). Also fixed: hdr_slot only knew 3 save slots, so Orc Head slots of save slot 4 were never kept.

## Testing

- `tools/run` script commands: frames + keys (L and R now match the GBA's own bits: L = 0x200, R = 0x100; they were swapped before), `shot`, `peek`, `poke <addr> <u32>`, `watch`, `break`, `save`/`load` states.
- Story-slide test: from gameplay, poke the pending state block 0x030041F0 = {0x87, 0, slide, level}
  (what script command 0x1B, 0x08018670, does) and check the game ends in state 1, or 0x19 then 9 for endings.

## Options menu (game state 6)

- Rows: Music Volume, SFX Volume, Quick Skill Select, Auto Healing, Fast Discard, Difficulty, Language Select, Credits. Cursor is [0x030041B8]; row i is drawn by 0x08036AE8 with text 0x39 + i at y = 0x20 + 16*i. Difficulty (row 5) is skipped when Options is opened from the title screen.
- Working copy of the settings is 0x03002080 (+0 music, +1 sfx, +2 quick skill, +3 auto heal, ...). The saved copy is the bit field at 0x03005820 (0x030057F0 + 0x30): bit 3 quick skill, bit 4 auto heal. Leaving Options calls 0x080265C0, which copies them into each hero's flags at player + 0x19A (bit 1 quick skill, bit 0 auto heal).
- Quick Skill Select: with it on, the Skills page (state 0xF) shows A, B and R badges on three skills, and in play holding L and pressing A, B or R uses that skill (player + 0x191.. holds the slot map). Verified in the core: L+A fires the A skill.
- `tools/nolanguage.py` removes Language Select: 7 rows, Credits in row 6, label helper at 0x0809E800.
- `tools/noquickskill.py` (after nolanguage) hides Quick Skill Select: row 2 not drawn, rows below move up, cursor skips it (helpers 0x0809ED00). Skill Spirit cost: the hero's skill table pointer at player + 0x1C (ROM, 40 bytes per skill), cost u16 at +4; 0x080430E8 checks it before a Quick Skill.

## Side-quest dialogue

`tools/sidequestdialogue.py` replaces `tools/nodialogue.py`: story dialogue stays skipped, but dialogue ids 21, 28-30, 33-35, 37, 41 and 48-53 (table 0x08050CE0, the side quests that give a reward) still open their box. Hook 1 (bl at 0x0801AD9E inside 0x0801AD9C) returns to the caller for any id not in the bitmap; hook 2 (bl at 0x0801846E in script command 0x08018454) sends multiplayer and non-allowed ids down the existing skip path at 0x08018484. Checked in a Unicorn harness: allowed ids reach setState(0x11), others reach the follow-up action 0x0800C4AC, multiplayer always skips, stack balanced.

## Fades and level loads

- All screen fades are loops of BLDY (0x04000054) steps with two vblank waits (0x0802A398) per step: 0x0803D354, 0x0803D4B2, 0x0803E07C, 0x0803E15C, 0x0803E1E0, 0x0803E348, 0x0803E388, 0x0803E414, 0x0803E658. Loading a save measured 28 frames fade out, about 36 frames of black (state 1 init 0x08031634 doing real work, one vblank wait), 32 frames fade in (0x0803E148, called at 0x08031DBA).
- `tools/fastloads.py` drops the second wait (fades take 16 frames) and sets EWRAM 0x0203FFF1 during state 1 setup (set at 0x0803163E, cleared at 0x08031DBA). The Play Room fast-forwards while it is set. mGBA keeps IWRAM directly after EWRAM, so in the emulator heap EWRAM = IWRAM base - 0x40000 (confirmed in the browser).
- Doors (measured in the Wide engine, v229): when the hero touches an exit the game writes the next level to IWRAM 0x030041F8 about 3 frames before its fade out starts; 0x03004174 keeps the old level until the load ends (0x0203FFF1 clears) and the game state 0x030041B0 stays 1 the whole time. A door to the story screens writes 0 (state 10 follows). Fade out ~14 pictures, black with 0x0203FFF1 set, fade in ~6-15 pictures (picture brightness steps of 3-17 out of ~75).
- Wide view camera (320 x 240 picture): hero (+0xAE, +0xB2 of the hero object) sits at column 160, row 138; the view's top left is held to x in [-40, map width - 280], y in [-40, map height - 214] (map sizes = the Story map's SZ, same pixels as maps/L pictures). In general: margins (w - 240) / 2 and (h - 160) / 2, bottom 14 rows sooner. No game variable holds it (checked IWRAM and EWRAM against 4 template-matched views). The small screen (native view) shows the middle 240 x 160 with the HUD in rows 176-200.
- `recomp/playroom/seamless.js` (v229) hides the door fade with a flight over the 3D World layout; see its header.

## Link play (2 players)

- `tools/link2.c` keeps the SD (all connected) bit of SIOCNT up to date every frame; with libmgba 0.10.2 the master never saw it and no transfers happened.
- `tools/link2.c` runs two GBAs in one process with a small multiplayer-mode (SIO_MULTI) link driver: the master's SIOCNT start latches both SIOMLT_SEND words, and after the transfer time each GBA gets SIOMULTI0-3, its ID and the SIO interrupt. Cores take turns by scanline. Build: `gcc -O2 -o tools/link2 tools/link2.c -lmgba`.
- Verified 2026-11-06: both GBAs pick Multiplayer, load a save, see the same "Choose your path" screen (the master chooses), and enter the same level with both heroes on screen (about 3.7 transfers per frame).
- Browser build (2026-11-06): libmgba 0.10.5 for wasm with emscripten 3.1.6 from apt (`emcmake cmake` with SDL/Qt/zlib/png/etc. off, then in CMakeCache.txt clear the HAVE_* checks emscripten fakes, keeping HAVE_STRDUP/STRNDUP/LOCALTIME_R/*LOCALE/STRTOF_L, and add `-DDISABLE_THREADING -D_GNU_SOURCE`). `tools/link/build.sh` links `tools/link/web.c` into link.js + link.wasm (~600 KB). Both GBAs run in about 4 ms a frame on a desktop, and runs are deterministic (same RAM hash every run).
- Play Room "Play together": each page runs both GBAs and exchanges only buttons through the room capability's presence (latest-wins, ~30 updates/s): `{f, k: last 40 frames of buttons, hs: RAM hash every 120 frames, pi/po: ping}`. Input delay = half the measured round trip + 3 frames (4-24). Host = player 1 (link master). Guest builds the game with the host's mod/stats/skills and must match its CRC; both saves travel in presence at the start. Tested with two simulated players at 40 ms and 150 ms one-way latency: 60 fps, matching hashes, both in the same level.
- Story map (v138, Jordan 2026-11-09): Story map button on the title screen / main menu. Data read from the game: mission starts (path table 0x08283030: King = Aragorn/Legolas/Gimli, Rohan = Eowyn, Wizard = Gandalf, Hobbits = Frodo/Sam, confirmed by the story-scene texts), and each level's exits. Exits are spawn records of type 3 (constructor 0x080325D8 via spawn table 0x08050444 index 2, touch 0x08014D41): in the level's spawn blob [0x03003234] (u16 group count, u16 group offsets, u16 item offsets) each record has +8 type, +0xC x, +0xE y, +0x12 entry point, +0x13 destination level. Script blob [0x03003248]: u16 count, u16 offsets, commands = u32 opcode + args, length table 0x08058210[op], handler table 0x08050838 (op n at index n-1); op 5 = dialogue (u16 id at +4), op 19 = level change (+4 level), op 28 = story scenes (+6 first slide, +4 level after). Side quests = levels whose scripts open the reward dialogue ids (Camps 30, Campsite 1, Corsair Camp 2, Waterfall 61, Edoras Fields 109, Deeping Outskirts 111). tools/storymap/ has the dump/parse scripts (mGBA runner warps to each level and dumps RAM) and the page code.
- Bonus maps tab (v139, Jordan 2026-11-09): Moria 82 Hall Top, 83 Long Stairs, 84 Treasure Hoards, 81 Hall, 49 Balin's Tomb; Amon Sul 121 Tower only (levels 118-120 have no map data); Hornburg 46 Fortress, 47 Valley (44, 45 empty); Entwood 37 Clearing, 38 Copse, 39 Entwash, 36 Campsite. Spawn record +0 holds the live object once spawned; enemy kind = object + 0x61, hit points = stats table 0x08057518 (20 bytes per kind) + 6 (orc 19, Uruk 72, trolls: kind 39 350, kind 40 250; Witch-king kind 69). Spawn type 29 = ordinary enemies (record +0x10 = species, kind from 0x08282838); type 22 spawns the trolls (Treasure Hoards 2 x kind 40, Balin's Tomb kind 39, Entwood Campsite kind 39 with 525 HP); type 24 = the Ringwraiths on Amon Sul. tools/storymap/kinds.py teleports the hero to each record and reads the kinds.
- Enemy counts (v140, Jordan 2026-11-09): stats table 0x08057518 (20 bytes per kind): +6 hit points, +8 experience (the kill handler 0x08011A28 passes it to 0x08010538, halved for some multiplayer kills). Enemy spawn records: r[16] picks a group of kinds (the game rolls one of them), so unspawned records are counted by the size class seen for the same (type, r[16]) elsewhere. Sizes: small < 40 HP, medium < 150, large >= 150; boss kinds 47 (Above), 60 (Shelob), 61 (Minas Tirith Gates, 100 HP / 600 XP), 63 (Steward's Tomb, 500 HP), 69 (Witch-king, 50 HP / 300 XP), 67 only in Black Chasm (999 HP / 5 XP; it also stands in the Docks and a Campsite). Kinds 83/84 (164 HP) are spawners. Kinds 74/75 (0 XP) in Orthanc are not enemies. tools/storymap/counts.py + model.py.
- Overhead map pictures (v142, Jordan 2026-11-09): tap/click a story map block to see the whole screen from above with no monsters. tools/storymap/cap.py warps to each level on a capture ROM where the exit touch literal (ROM 0x326A4) and the level-change script ops 19/28/44/56 point at a bx lr (0x0800C5F1), so teleports never leave the level; it turns off sprites (renderer disableOBJ), moves the hero by writing all six position fields (x at hero+0xA4/+0xAC/+0xCC, y at +0xA8/+0xB0/+0xD0, hero pointer [0x03003C00]) on a 160x100 grid, reads the camera at 0x030020F8/0x030020FC and pastes the top 136 rows of each shot (above the HUD). Shelob's Lair (115-117) draws its lantern glow on BG1, so BG1 is turned off there. Lossless WebP is about 3x smaller than lossy for these pixel maps (19 MB for 117 screens). The pictures are game graphics, so they live only in the private Play Room and project files, not in the repo; the phone page shows 'No picture' for now.
- Siege layout picker (v145, Jordan 2026-11-10): Siege tab on the story map with 8 spots (NW/NE corners, Black Gate, middle, SW/SE corners, Outer Gate approach, Helm's Deep fixed = level 46). Picks are saved to the account db doc data/users/<id>/siege-layout {slots:{nw,bg,ne,mid,sw,app,se,hd}} plus localStorage rotk-siege. Hero walking speed measured on Hornburg Valley: 1.5 pixels a frame (90 a second, camera moves the same), so hero positions are screen pixels. Walk time shown = long side of the screen picture / 90 (tools/storymap/walk.json). Exit records are mostly one per screen (entry points live elsewhere), so exit-to-exit distance wasn't usable.
- Siege v146 (Jordan 2026-11-10): 5 x 5 grid, keys r{row}c{col} (rows A-E top to bottom), Helm's Deep fixed at r5c3, defaults r1c3 Black Gate 58, r4c3 approach 47; old v145 keys (nw, bg, ne, mid, sw, app, se) are mapped over. Screens grouped by look (LOOK in storymap.js, sorted by eye from contact sheets): Woods, Plains, River & water, Ships & docks, Camps & houses, Snow & ice, Lava, Wasteland, Mountains, Red rock, Fortress, City, Dwarf halls, Caves, Ruins.
- Entrances and exits (v147, Jordan 2026-11-10): tools/storymap/ent.py warps to each level, puts the hero on every exit record (type 3, x/y at +0xC/+0xE, entry +0x12, destination +0x13) on the normal ROM and reads the level (0x03004174) and hero position (hero+0xAE x, +0xB2 y as whole pixels) after the move. 104 of 142 exits changed level; the rest are locked until a story step, lead to level 0 (bonus map end), or play a story scene into another level. Way-in points = arrival spots plus each level's warp start. Stored as thousandths of the picture in ee.json. Siege rotate/mirror is saved per spot as tf {r: 0/90/180/270, m: mirror, v: flip} in the siege-layout doc; plan only (the game's art is drawn from one angle, so in-game rotation isn't possible; left-right mirroring might be, later).

## Engine limits for big scenes (2026-11-10)

Measured on the original ROM in mGBA (Hornburg Valley, level 47) with `tools/engine/build_spawntest.py`
(test-only ROM that clones the level's enemy groups next to the hero) and `tools/runprof.c` (cycle-weighted profile).
- Objects: one pool of 256 objects of 0x148 bytes (0x0800064C: malloc 0x14800 at [0x030015B8], pool head 0x030015C0,
  alloc 0x0800169C -> 0x08030518) plus a 40-object pool at 0x030015C4. Live list 0x03002420. Monsters, missiles, items
  and effects all share it. 102 extra monsters (158 objects) still spawned and ran, so the pool is not the first limit.
- Groups: 0x0800C0EC(group) spawns every record of a spawn group whose +0 pointer is 0 (constructor table 0x08050440
  by record type +8); triggers call 0x0800C4AC(group, script). Hornburg Valley enemy records are types 25/26, trolls 22.
- Counters: 0x030041A4 counts game frames (30 a second), 0x0300411C counts VBlanks (60).
- Speed: game frames per second with extra monsters near the hero: +8: 30, +16: 30, +24: 25.5, +32: 21, +34 (all
  groups once): 16, +68: 11, +102: 8. With nothing extra the CPU idles about half of each frame in the VBlank wait
  (0x0802A3xx). The cost is spread over every object's update (AI, movement, animation, mixer), so a faster CPU is
  the main fix: about 2x for ~40 monsters on screen, 3x for ~70.
- Sprite tiles (OBJ VRAM, 1024 tiles): 0x08049AB8(gfx, bytes) finds a free run in the bitmap 0x030022D8 (1 bit per tile,
  ARM search copied to 0x03007690, returns 0xFFFF when full), marks it (0x08049C80) and uploads; free 0x08049C28.
  Frames are shared and refcounted per anim set (0x08003240..0x0800328E). With +68 monsters the search failed 403
  times in 60 frames (callers 0x080032A4 and 0x0800332A), so sprite frames go missing, and the search is ~13% of
  the CPU time. Big frames ask for up to 99 tiles.
- OAM: entries go through 0x08036540 into the shadow buffers at [0x03004B40] (two 0x400 halves), count byte
  0x03004220 (stops at 128), 0x080366A4 hides the rest. Seen at most 83 entries with +68 monsters, so 128 is close.

### Engine upgrade results (2026-11-10)

- CPU speed (recomp/gbarecomp-cpu-speed.patch): runtime_tick charges each non-halted instruction 100/speed
  of its cycles. `GBARECOMP_CPU_SPEED=<percent>` or `rotk_cpu_speed(pct)` from the web page (100-800). Native
  headless with the PC ROM + 68 extra monsters next to the hero: 6.4 fps at 100%, 14.6 at 200%, 24.8 at
  300%, 30 at 400%; +102 monsters 22 fps at 400%. Test kit in recomp/stress/.
- Extra sprite tiles (recomp/gbarecomp-obj-ext.patch + tools/engine/bigsprites.py): the engine gets 128 KB
  of VRAM (0x06018000-0x0601FFFF = OBJ tiles 1024-2047); writing 0x4B58 to IO 0x040000E0 turns on
  "OAM attr0 bit 12 = tile bit 10" (the game never uses OBJ mosaic) and the register then reads 0x584B.
  The ROM patch rewrites the sprite-tile bookkeeping in C (alloc 0x08049AB8, mark 0x08049C80, free now
  0x08049CCC, free later 0x08049D24, per-frame fold 0x08049984, resets 0x080499F8 / 0x08049A54 /
  0x08049A8C): on that engine the use bitmap A at 0x030022D8 grows to 256 bytes over the old freed-this-frame
  bitmap and that bitmap moves to VRAM 0x0601FF00 (tiles 2040-2047, kept marked used); elsewhere it keeps the
  original 128-byte layout. EWRAM 0x0203E800 is NOT free: the level script/spawn blob (0x2C00 bytes from
  0x08032BB8, pointer 0x0300324C) covers it. Seven places put a tile into an OAM entry or template with
  `& 0x3FF` (0x08002D6A, 0x0800262C, 0x08039406 frame drawers; 0x08002C72 next piece of a template sprite;
  0x08002BE6, 0x08003398, 0x08047B20 template stores); bigsprites_stubs.s keeps bit 10 in attr0 bit 12 there.
  Test: +68 monsters at 400% used up to 2015 tiles with clean pictures, and OAM then sits at 128 every
  frame (without the extra tiles it varied 64-128), so 128 OAM entries is the next limit.

### Extra sprite tiles in the page-built ROM (2026-11-10)

- The page-built ROM (buildGame, 16 MB) has no big free area; bigsprites code goes in the zero run 0x2833C5-0x2862A8, at 0x284000 (same as the PC ROM).
- The code must stay below ROM 0x400000: the tile sites call it with Thumb `bl`, which reaches only 4 MB. At 0xFFD000 the `bl` wrapped and the game hung at Select Hero. bigsprites.py now refuses an out-of-range offset.
- `tools/engine/bigsprites_buildgame.js` is the buildGame step (made by `tools/engine/bigsprites_js.py page.gba page-bs.gba` after `bigsprites.py page.gba page-bs.gba 284000`). It checks the original bytes first, then writes the patch. It goes just before the "All four Bonus Maps paths open" step.
- Checked: node buildrom.js with the step gives the same bytes as bigsprites.py; in mGBA (no extra sprite memory) the game plays the same as without the patch (same pictures after boot and 1800 frames).
- The page must ship this ROM step and an engine regenerated from that ROM (with gbarecomp-obj-ext.patch) together: the generated code has to match the ROM bytes.

### More than 128 sprites (2026-11-10)

- The game appends OAM entries through 0x08036540(index = count, entry) into a shadow buffer at [0x03004B40]. There are two buffers (0x03004340, 0x03004B80), each with two halves of 128 entries, and the halves differ only in entries hidden on alternate frames (0x08036590). The count byte 0x03004220 stops at 128.
- 0x080366A4 ends a frame: it hides entries count..127 and sets [0x030040B0]+0x38. The VBlank IRQ (0x0802A10C) then DMAs one half (by [0x03001F18]) of the buffer that is not [0x03004330] to OAM, stores the count in 0x03004B70, resets it, and swaps buffers. 0x080366EC clears everything.
- Engine (`recomp/gbarecomp-oam-ext.patch`, on top of obj-ext): with the extra sprite memory on, OAM becomes 8 KB. Entries 128-250 are drawn from 0x07000400, after entry 127. BG priority keys move from p*256+128+layer to p*256+251+layer so OBJ indexes up to 250 fit, which changes nothing for 128 entries. The native draw-jobs path is skipped in this mode.
- Game (`bigsprites_init.c`, same ROM step): the four OAM functions are rewritten in C and allow 251 entries when the engine has the memory. Shadow copies of entries 128-250 live at 0x07000800 (buffer 0x03004340) and 0x07001000 (buffer 0x03004B80), with half B at +0x400. A stub at 0x0802A164 copies the shown half into 0x07000400 in the same VBlank as the game's DMA.
- Test at Hornburg Valley with 68 extra monsters and 400% CPU: up to 246 sprite entries are visible, and monsters are drawn whole where they were missing pieces before. Game speed was 24.8 fps (23.6 without the extra memory). In mGBA the game plays the same as the original.

## Hero walking, facings and pictures (16-facing test, 2026-11-11)

- Hero update 0x080236B8 (object + 0x14 = 0x080236B9, set from the literal at 0x08025CA8 when the hero is made).
  Player = object + 0x96. D-pad -> direction 0-7 (0 up, clockwise) or -1: 0x08029DF0(player) (held keys 0x0300407C,
  table 0x08062A60). Walk velocity 0x08001C80(out, flags, dir, speed + 0xE4): unit vectors 0x08282150 (2:1 ground,
  diagonal = (0.894, 0.447)) or 0x08282190 when flags + 0xE8 & 0x1000000. Velocity ends in + 0xB4 / + 0xB8; the move
  step 0x080023C0 (after the update) makes + 0xCC from it and the object loop (0x080007D6) copies it to + 0xAC.
- Facing + 0xF8 (0-7), anim kind + 0x95 (4 stand, 6 walk; Frodo: 12 frames each), picture set by
  0x08000D58(object, table + 0x88, kind, DIR5[facing]) with DIR5 = 0x08050418 (0 1 2 3 4 3 2 1); facings 5-7 flip
  (+ 0xDF bit 0x10). Table: kind -> 5 entries of 16 bytes {tiles, frames header, 0, hold time}; + 0x24 is the entry
  in use. 0x08000DE8(object, frame) shows a frame. Frodo's table 0x0806170C (56 kinds), Eowyn's 0x080622DC.
- Frames header (12 bytes): + 6 frame count, + 8 biggest frame in bytes, + 0xA / + 0xB extra words / 6-byte boxes per
  record; then u16 offsets (from + 0xC). Record: flags (0x20 LZ77, 0x40 the game's packing via IWRAM 0x03003940,
  0 raw) | part count, 0, width, height, u16 tile offset, u16 bytes, + 0xB boxes, then 4 bytes per OAM part:
  bits 0-8 x, 9-17 y (signed), 18-19 size, 20-21 shape, 22-31 first tile. Sprite tiles are allocated per picture.
- ROM 0x9F000-0x9FFFF is the 16-facing hook (tools/turn16), 0x94400 its crossbow pictures. Since v176 the hero pictures are
  past 16 MB (ROM 0x1000000, gen16all.py, all 8 heroes); 0x8A000-0x943FF (Frodo's old block) is free again in the page's build.

## Siege map: Helm's Deep in one map (2026-11-19, v197)

Built by `tools/siege/build.py ROM OUT --base 0x1500000`, put in the page by `recomp/playroom/siege-v197.py`.

- Level table 0x08069A58, 0x4C bytes per level: +0x00/+0x04 tile lists A0/A1 (ascending tileset indices loaded into
  consecutive VRAM slots by 0x080324C8(tileset, list, var)), +0x08/+0x0C layer A map/metatiles (BG3, max 1024 tiles),
  +0x18/+0x1C layer B map/metatiles (BG2, max 512 tiles), +0x28 collision defs (16 bytes = 4x4 subcells of 8 px),
  +0x2C collision cell map (u16 count header, low 12 bits per cell = def), +0x38 tileset, +0x3C palette.
- Every blob goes through the decompressor 0x08019D54: header type in bits 4-7, size in bits 8+; type 0 is a raw copy
  (size a multiple of 4), so new data can be stored uncompressed anywhere in the 32 MB ROM.
- Maps: [w, 0, h, 0] then u16 cells of 32 px; metatile = 4x4 u16 tile entries. EWRAM buffers are fixed:
  maps/collision 0x2810 bytes each (max 5126 cells), metatiles 0x8010 bytes each (1024 per layer).
  Layer A metatiles past 1024 still work if placed in the layer B buffer at the address index n lands on (B loads after A).
- Collision: low 3 bits 1 or 2 = blocked, 0/3/7 walkable; bit 3 = raised. Read by 0x08034770.
- Spawns: object table 0x0806C0F0, 12 bytes per level, +4 = blob (entry points, then parts; part1 holds the record
  groups: [0] type, [4] x, [6] y; 19 torch, 3 exit, 25/26/22/14/8 enemies/ladders). Siege keeps only torches.
- Hornburg Valley (47) sits at (1296, 480) px from Hornburg (46). The Siege map is 66 cells wide, 37 cells of new
  ground added north, in unused level slot 45. Layer A needed 1259 tiles, merged by look-alike to 1020.
- Warp = level to 0x030041F8, 5 to 0x030041F4, 0x81 to 0x030041F0 (the Levels button), works in 1-player and P2.

### Siege fort and drawn tiles (2026-11-19, v201)

- The Siege map is now cropped to a smaller fort (tools/siege/build.py, FORT_* constants): map starts at
  joined-map tile x=104 (right of the big tower) and 40 rows above the old top, 160 x 200 tiles.
- North gateway drawn in tools/siege/build.py `draw_gate` (own art, painted in Python), each 8x8 tile
  mapped to the best of the level's palette banks 14/11/15/10/8. Shrubs cleared below, merlons removed above.
- Tile loader 0x080324C8: chunk k entry is at tileset + 4 + 8k = (u16 storage, u16 count, u32 offset from the
  tileset start). Every chunk but the last must hold 1024 tiles (the loader adds counts but steps the base by
  1024). Decoder 0x08019EDC takes the storage kind from the entry (not the data): 0 = plain CpuFastSet copy of
  count * 32 bytes, 6 = the game's packed format. New tiles: copy the header, keep chunk 0 via a wrapped
  offset, store chunk 1 again as plain data with the new tiles appended (numbers 1413 + k for Hornburg).
- Vendors: object type 17, byte 8 = kind (0 forge, 2 spirit shrine); they show and work in slot 45 although
  Hornburg (46) has none.

- 2026-11-21 v235 (sharp-v235.py): the HD picture was drawn on a canvas capped at 1280 wide / 3 px per game pixel and the
  browser stretched it (bilinear blur, ~2.6x on a sideways iPhone). Now the last lighting pass renders into a 3x texture and
  one pass (5-tap Catmull-Rom + CAS-style sharpening, 4 taps, clamped) draws it at the screen's own pixels (cap 2880).
  Slow check is a trial ladder (full res -> 3x -> Low -> raw): a step that doesn't raise the picture rate 10% (or to 40/s)
  is undone, so an engine-bound level (Moria on iPhone) no longer throws HD away.
- 2026-11-21 v236 (engine-v236.py, recomp/link/one/README.md "v236"): Moria on iPhone was engine CPU bound. Engine time
  was ~40% wide compositor + ~40% the 60 fps in-between pictures. New engine: ordered wide rows + tile cache (~15% less per
  picture, pixel-identical) and rotk_smooth(0..2). The page steps the in-between pictures down while the screen's refresh
  count (rotk_tick_stats[0]+[1]+[2] a second) is under 52 for 3 s in a level, and tries back up after 20 s at 55+
  (backs off up to 160 s). Headless loaded test: level 0 held ~55-60 pictures/s where full smoothing gave ~40-45.
  Note: rotk_tick_stats[4] (timing resets) climbs when rAF intervals pass 66 ms, e.g. SwiftShader at full res; use
  GbrHost.plain = true in headless speed tests.

## Big maps and joined levels (2026-11-22, v243/v244)

- Maps, metatiles and collision can stay in ROM: the five loader calls to decomp 0x08019D54 (mapA 0x0803EEC6, mapB 0x0803F04E, metaA 0x0803EF8A, metaB 0x0803F0CA, collision 0x0803411C) go through stubs (tools/bigmap). A blob whose first byte is 0x01 is "ROM-backed": only the data alias pointers (base+4: 0x03005fb4, 0x0300586c, 0x03005fbc, 0x03005fc0, 0x0300206c) are pointed at ROM. The base buffers stay in RAM because the menu VRAM save (0x08032170) and the tile loader use [0x03005f8c] as scratch.
- New ROM code is only seen after an engine regen from the page ROM (recomp/link/one/regen.sh runs bigmapfuncs.py for the extra functions).
- Water-mode levels keep BG1 water at char 0 slots 944-1007, so layer A tile sets must stay under 944 and B under 512. A joined map bigger than that swaps tile sets by hero y: bm_frame (hooked at 0x08031ED4, 0x08031ED2 belongs to orcslots) reads the 'BMAP' table at 0x09700000 and reloads both lists with 0x080324C8 when a check halfword in VRAM is not the expected one. Tile lists must be in ascending tileset order.
- Flooded Field (51) + Tower Base (55) = level slot 51, 83x129 cells, data at ROM 0x1700000 (tools/join: fill.py -> level.py -> recomp/playroom/join-v244.py). Ground between maps: gravel8.py (8 px tiles chosen from the pairs seen in the maps), shore8.py (water closes in a curved shore), objects cut by the old edges cleared, Flooded Field's wall gets the end it has at its own gap. 8 px drawing makes most cells unique (about 10,000 layer A metatiles); that is fine from ROM.
- Headless test runs about 3 fps, so walking tests barely move. Check walking data by comparing collision classes (land/water/shore) of the new ground with the original maps instead.

## Save on exit (Play Room v278, 2026-11-28)

- `tools/autosave/autosave.c` at 0x08093000 saves the hero into the session's slot the way the pause menu's Save Game
  does (0x08030F08(1): 0x0804711C, packer 0x0803C6CC(HDRS + 0x70 slot, [0x03004174]), the slot write (orcslots
  save_wrap), 0x0803CD6C, 0x08047128) without the slot screen. The session's slot is the nodupe lock (0x0203FFF0 =
  slot + 1, set by Load Game and Save), its page SESSPG. A new game that was never saved has no slot.
- The state dispatcher 0x0803322C calls table[state].update (table 0x0806C828, 12 bytes per state: init, update,
  exit) through the bx-r0 veneer 0x0804E090. Pointing state 1 (0x6C838) and state 0x0A (0x6C8A4) at interpreted
  hooks works in the 1-player Wide engine with no engine rebuild and no slowdown. State 0x10's update (0x6C8EC) is
  never called through the table in the Wide engine, so the pause save happens in the gameplay update that ends with
  0x90 pending (pause asked for). The 2-player engine in link mode stops on these hooks ("dispatch miss"), so v278 gave link games the original table entries (window.__linkRom); v279 compiles the
  hooks into the engine (recomp/link/autosavefuncs.py) and link games use them too. With P2 on one page, P2 runs
  inside P1's game, and the page's 2-player save keeping writes P2's record into P2's slot whenever P1's game saves.
- Pending state byte 0x030041F0: 0x81 level change, 0x8A Backpack, 0x90 pause menu, then the bare state number once
  it is running.
- The Wide engine writes the save chip to /data/saves/rotk-modded.sav a few seconds (wall clock) after the game
  writes it; ticks alone don't flush it. On leaving, the page builds the file itself from the same memory (EEPROM
  blocks of 8 bytes stored reversed: header 0-7, slot 8 + 14 slot or page 2 65 + 14 slot with heads 121 + slot,
  arrows 125 + 4 page + slot, stash 133 + 3 (4 page + slot)); checked byte for byte against the engine's file.


## Per-region loading (Play Room v280)
- The Isengard region's level data (slot 51, ROM 0x1C80000, 1,858,844 bytes) is no longer base64 text inside the page. It is the published file maps/x/R51data.wasm (.wasm only for the media type), fetched as the page opens (recomp/playroom/regions.js) and put into the game before it starts, in 1P, P2 and online (both pages fetch the same file, so the ROMs match). The page shrank to about 1.6 MB.
- Built with recomp/playroom/regions-v280.py IN OUT OUT_BIN. The engine sources now export rotk_rom()/rotk_rom_size() for a later step that swaps a region's data in while playing (engine not rebuilt yet).
- v281: region data while playing. A 1-player game starts without waiting for the region files; regions.js writes each one into the running engine's cartridge (M._rotk_rom(), engine ?v=281 = v279 + rotk_rom/rotk_rom_size exports, /tmp/rc/b2/oner1) when it arrives. A watcher every 4 ms holds the engine (_rotk_pause) while 0x030041F8 (next level) or 0x03004174 is a region level whose data isn't in, showing "Loading Isengard…". Doors write 0x030041F8 ~17 frames before the load, and a save load or warp (pending 0x81) was also caught in tests. 2-player engines (start or P2 joining) and online await all region data before they start. Test: tools/test/region-late.js (DELAY=33000: held 1 s at the warp, then 8.6 s at a save loading into 51, both then rendered correctly).

## Isengard forge yard (Play Room v283)
- tools/region/stamps.py places whole pieces of the game's own art from other levels into the region as key-colour stamps on the mountain layer (rock atlas, blocked spots, the original ground under them). Pieces are cut by object (props_scan.py, now LEVELS=52 for any level) or by a spot box [level, x0, y0, x1, y1]; the source level's ground is removed by matching its ground tiles (A layer, or B layer when A has none, as in L53 and L28). Each piece is nudged to the nearest plain spot and its spots blocked.
- Yard (tools/region/isengard.forge.json, Ring's west interior x 4800-5300, y 9700-10300): two Orthanc braziers (L53) as hearths, quench cauldrons with swords, empty cauldrons and ingot sledges from the Isengard pits (L52), all in the lore palette. Steam rises from the quench cauldrons; a vent [x, y, 1] draws dark smoke (rgb 26,24,24) over the braziers. Lighter grey smoke at the ground's brightness was invisible.
- Page build: recomp/playroom/forge-v282.py IN PACK MTN OUT V (swaps the slot's table entries, R51data.wasm and the mountain layer files).

## Isengard wolf kennels (Play Room v284)
- East interior of the Ring (x 6300-6650, y 9690-10030): a stake palisade pen with a rock den at its back, cut from the Rohan orc camp (L100), with a warg pack (PACK.json 'wolves' [6470, 9880, 3, 0]) living in it. Lore: "wolves were fed and stabled in deep dens beneath" (The Two Towers).
- L100 paints its ground (straw grass) as unique art on the lower layer and its upper layer is tile 994 (nothing) where empty, so tile-matched ground removal finds nothing. stamps.py source_opts {"drop_rows": [14], "b_empty": 994} drops the straw palette row tile by tile; cut options "key" (also drop pixels coloured like that row, "tol" 0 for wood that shares nearby browns), "drop" (more rows for one cut, the dirt row 4), "clear" boxes, "sat" and "dim" tone pieces toward Isengard's darker stone and wood. The camp's tents and bones are painted into the straw and dirt and don't cut cleanly; not used.
- Build: stamps.py ROM forge-stamped MTN tools/region/isengard.kennels.json OUT, then pack.py, then forge-v282.py.
- v285: firelight round the forge braziers (mountain-layer.js: each smoke vent also lights a flickering warm pool on the ground below it, drawn under the smoke) and bleached bones by the wolf den, lifted from Mordor's bone pits (L26, painted ground like L100: b_empty 570) with the cut option "bright" (keep only light groups and their dark outline).

## Fangorn's eaves (Play Room v286, plan step 6 first part)
- Where Isengard's east road ends at the mountain foot (about 5770-6040, 5600-6100), a dense grove of the game's own Entwood trees (L37) stands as Fangorn's eaves, darkened (sat 0.6, dim 0.62) for an old, gloomy wood. Until a Fangorn region exists, the trees close the way.
- stamps.py additions: source_opts "soft_green" (keep non-green pixels of dropped grass tiles, so a tree's roots and mound painted into L37's grass stay), cut options "degreen" and "tight", and compose cuts ({"compose": [[cut, dx, dy], ...], "tight": 1, "over": 1}) that draw copies back to front into one grove piece which may cover the plain's scattered debris. Config tools/region/isengard.fangorn.json, stamped after the kennels.
- v287: the south road toward the Fords of Isen is held by Saruman's orcs: a stake barricade across the road near the rim (L100 palisade), an Orthanc brazier as their guard fire (smoke and firelight) and a band of 3 orcs (PACK.json orc_bands [4290, 15730, 3]). Config tools/region/isengard.fords.json, stamped after Fangorn's eaves. Pieces can't be drawn over the drop (GR 0xFFFF spots have no rock overlay), so a stair down the cliff would need a layer change.

## Isengard colour check (Play Room v289, plan step 7)
- Looked over the whole region picture (tools/region/w3d_live full frame). The one thing out of the soot-and-ash palette was the flood water: the page's water (the game's own 32 px water, M51w.png) averaged rgb 50,107,104, a bright teal. mountain-layer.js now draws it with 40% of its colour kept and 90% brightness (about 73,96,95), close to the ruins' own small pools. The far valley's ochre (Rohan's plains) and Fangorn's green are meant to differ.
- v290 (plan step 2b, layout check, 2026-12-02): walking Isengard at 90 px/s, the Campsite to the Ring's forge yard was ~53 s with no place on it, and the west plain past the Gate had nothing. Added the orc war camp ruins on the west road (tools/region/isengard.warcamp.json, stamped after the Fords: L100's tent cut by hand with the new cut options "nodrop" + "poly" (its canvas shares the straw's palette row, so dropping the row removed it), L100's war cart, L100's fire ring (poly ellipse), two L52 skull piles and an L52 cauldron, plus orc band [4660, 7090, 3]) and the Watchwood west of the Gate (tools/region/isengard.watchwood.json: 7 L37 trees as darker Huorns in an open ring, three tones so copies don't read as stamped). L100's left tent is a mirror of the right one, so only one is used. mountain-layer.js vent [x, y, 2] = a camp fire on the ground: firelight pool on the vent itself (R 64), rising embers and thinner smoke. All places still reach each other (walkcheck); 3D World picture R51.webp ?v=290.
- v291 (plan step 9 polish, 2026-12-02): the L37 trees (Fangorn's eaves, the Watchwood) carried a speckled web of dark cracks from their cobbled root beds. stamps.py cut option "roots": y px (below it keep only light groups of "root_min" px or more, their outline, and solid shadow where a 5x5 window is "root_dense" full); used with roots 110, root_lum 100, root_dense 0.8, root_min 40. 3D World picture ?v=291.
- v292 (plan step 9, 2026-12-02): the broken dam of the Isen north of the Ring (tools/region/isengard.dam.json, stamped after the Watchwood). Two arms of the Flooded Field's own wall (L51 rows 108-124: free end cols 108-114, runs 20-31 and 61-80 ending in the crumbled end, east run 115-121, the free end mirrored with the new cut option "flip"), a 112 px breach, a reservoir behind and a stream out to a pool below. L51 cols 11-13 and 17-19 have gaps in the wall top and cols 32-40 a ruined patch cut as ground; cols 51-60 have void bars. stamps.py "water": outlines whose plain spots become water 0xFFFD; mountain-layer.js draws 0xFFFD like the flood plus a dark mud bank (fv < 0.8) on an 18 px tent over the spots, so its 8 px steps curve. List cuts take "over" too.
- v293 (2026-12-02): where the palantír fell. Ground items in level object lists are type 0x0A records (12 bytes: 0a000000, x, y, +8 kind, 0, 0, 0); 0x0802EE0C spawns them (update 0x0802F130) unless the kind's bit is set in the save's Artifact byte. Kinds 0-12 are the Artifacts (text 568 + kind; 13 = A Gem). The original hides Saruman's Palantir (kind 2) in Orthanc, level 53 at (493, 169). PACK.json 'finds' [[5776, 10520, 2]] adds it at the foot of Orthanc's stairs in the region (Wormtongue threw it from the window onto the steps); the one save bit means it can be taken only once, here or in L53. Its ground sprite is the game's own orange-swirled orb.

## Byte map runs on the live page (2026-12-03, Phase 1.5)
- `node tools/bytemap/rom-writes.js SITE ROM OUT.json` now runs the real page through buildGame and boots the game (about 3 min). On v293: 299 recorded patch runs, 227 owner ranges, 5 overlap groups, all intended and listed with reasons in `tools/bytemap/allow.json`. Any other overlap exits 1.
- Why earlier runs never started the game: the watcher wrapped every 16 MB+ array, including the engine's own wasm bytes (WebAssembly.instantiate refuses a Proxy) and the built ROM passed to File/Blob. Now only arrays made inside buildGame are watched and its result leaves unwrapped.
- Copies made with `slice()` skip the Uint8Array constructor, so `installHeroes(romBytes)` (all the early patches) was invisible until slice was hooked too.
- Recording each changed byte as its own run (zero bytes in the T32 pictures break runs) made 6.9 million entries; one span per `.set()` call keeps it to a few hundred.

## Card checks, page side (2026-12-03, Phase 1.5)
- `tools/bytemap/page-watch.js` (init script for region-walk.js: `PASSES=1 INJ=tools/bytemap/page-watch.js PROBE=tools/bytemap/page-dump.js`) records every page write into game memory per 64-byte card, with the page line. `python3 tools/bytemap/page_cards.py SITE dump1.json dump2.json` names owners and fails on page writes outside game RAM, into the ROM at run time, or two page features on one card without a reason in page-allow.json.
- v293, 1P + 2P walk on the Isengard region: 16 cards, 0 problems. Writers: v194 feel hook, v247 sky palettes (palette RAM and the EWRAM copy at 0x0201B1C0), v279 autosave mailbox, orcslots quiver mailbox, v177 chasing-enemy flag, LOCAL_P.
- 2-player engines keep each game's palette RAM 0x48000 past its EWRAM (rotk_pal only knows 1-player).
- The 65 RAM addresses the hooks name in 0x0203E000-0x0203FFFF: no address has two different names in two tools.
- Still to do: the engine side (the game's own CPU stores, DMA, VRAM/OAM/save) needs a store hook in the gbarecomp runtime and an engine rebuild on the build box (recomp/link/one/README.md).

## Change report (2026-12-03, Phase 1.5)
- `tools/bytemap/check.sh LIVE_SITE NEW_SITE ROM OUTDIR`: byte map of both (the new one must pass) and `change_report.py`: site files added/removed/changed, page lines changed grouped by feature comment, and every 4 KB page of the built ROM that differs with the features that write there.
- v292 -> v293 check: index.html (4 one-line changes: region data size/version keys, PACK finds), maps/x/R51data.wasm (+24 bytes: the palantír), ROM 0x1E45000-0x1E47000 (the region data block). Matches what v293 was.
- rom-writes.js now owns big placeholder blocks too (REGION is zeros at build time, filled by regions.js), and owners come from the headline of a comment block (tools/bytemap/owners.py for the Python tools).

## Scripted test runs for every update (2026-12-03, Phase 1.5)
- `tools/test/update-tests.sh SITE OUTDIR` (~12 min, cloud): walk-1p and walk-p2 (5 warps across the Isengard region, the hero must move at each), cards (page writes, page_cards.py), online (online-pair.js: both pages' sync hashes equal, no banner), save-load (region-late.js RELOAD=1: story level -> level change into the region -> auto-save -> leave -> reload lands back in level 51). One PASS/FAIL line each, exit = number of failures.
- v293: all 5 PASS (online hashes equal at frames 1440/1560; reload back in level 51 in play).
- Not covered yet: walking through each cave/building door of the region (needs door positions per region) and the engine-side card check.

## Card checks, engine side (2026-12-03, Phase 1.5)
- Test engine (recomp/link/one/README.md "Card-check test engine"): a bus write observer per game records up to 4 writer PCs per 64-byte card (EWRAM, IWRAM, palette, VRAM, OAM, save). Installing any observer turns gbarecomp's direct RAM fast paths off, so every CPU store and DMA reaches it. Generated code sets g_cpu.R[15] at every instruction, so R15 names the writer exactly.
- `tools/bytemap/engine_cards.py BYTEMAP.json dumps...`: owner of a writer PC = the byte map's feature for that ROM byte (hook code), else game code; fails when game code or DMA writes the mod RAM area (EWRAM 0x0203F000-0x0203FFFF) unless engine-allow.json names the writer.
- v293, 1P + 2P walks: 3322 cards written; 24 in the mod area. Only foreign writer there: 0x0804DEFE, the game's EEPROM read routine (0x0804DEE8), which the hooks use to read save blocks into their own buffers (allowed with that reason). 94 game cards are written by hook code (expected: hooks change game state).
- The game itself uses EWRAM up to at least 0x0203ED80 (save routines at 0x08032EDE..), so mod RAM must stay at 0x0203F000 and above.
- /tmp/rc persists between sessions here: the build box at /tmp/rc/b2 had a full older setup; gbarecomp/build and weblinkrt there are Makefile builds (use cmake without -G Ninja, or another dir).

## Page from modules (2026-12-03, Phase 1.5)
- `tools/page/split.py PAGE OUTDIR --version vNNN` cuts the page into modules (HTML pieces, main-script pieces at top-level statements with their comment block, every later script), each with a generated header (feature, source lines, ROM offsets written, IWRAM/EWRAM offsets touched, window.__ names, element ids); `tools/page/build.py OUTDIR OUT [--check LIVE]` joins them without headers.
- v293: 50 modules in recomp/page/src, rebuilt page byte-identical to live. Workflow in recomp/page/README.md.
- Big modules are whole functions (startGame 1630 lines, wideP2 700): cutting inside a function would change its closures, so they stay whole for now.

## Story-script survey (Phase 1.5, 2026-12-03)

`tools/story/survey.py ROM recomp/page/src docs/story-survey` reads every level's object data from the original ROM and
writes docs/story-survey/survey.md (+ .json): per level its entry points, doors and where they lead, Artifacts, vendors,
record counts by type and script-section size, plus each hero's chapter order and the story slide chains. Totals: 130
levels, 179 doors, 8 Artifacts, 82,620 script bytes. A level's record parts are variants of the same rooms (same records
at the same places), so records are counted once. The slide table does not say which level a chain starts: the last
slide's +0x24 byte is the setState2 mode, and the level comes from story progress ([0x030041BC]) at run time. Many record
types are still unnamed ('?'); a joined level must keep every door, Artifact, vendor and script the survey lists.

## Door walks in the update tests (Phase 1.5, 2026-12-04)

tools/test/update-tests.sh check 6 "doors": for each covered door of the region (DOORS="name:x,y:level ...", default
Orthanc 5745,10450 -> 57 and the tunnel mouth 5505,10790 -> 54) it warps beside the door and walks up into it, in
1-player and 2-player (BOTH=1 warps the second hero alongside), four runs side by side. Pass: the game is in play in the
expected level, the picture inside isn't black (mean brightness of the play area >= 20), no page errors. region-walk.js
now logs "level k {lv, st}" after each walk (DOORWAIT ms first). v293: all six checks pass (~16 min).

## Region pipeline as one command (Phase 2 item 1, 2026-12-04)

tools/region/build.py RECIPE ROM WORK [--check SITE] runs a region's recipe (tools/region/isengard.build.json, 19 steps)
with per-step skip-if-unchanged hashing; tools/region/README.md has the workflow. The Isengard rebuild from the ROM
matches v293's R51data.wasm, M51data.wasm, M51r.png and M51g.png byte for byte (about 3 minutes from scratch).
What it took: the inputs that were made by hand in scratch scripts became tools — borders.py (the border map, picture 19,
from world-layout.json; Moria and the Paths of the Dead own no surface), orthanc_block.py (tower top fixes + the horns'
footprint with each row's collision filled from first to last blocked spot), orthanc_top.py takes its paths as
arguments. Random placements that are live are frozen: props.py --freeze writes a place config with the scattered
props as fixed ones (isengard.ring-props.json reproduces props8 exactly, with no region.pkl inputs); scatter.py
--replay places an earlier run's scatter.json (needed because scatter keeps clear of PACK orc bands and wolves, and the
bands added in v287/v290 moved one of 4,220 debris pieces when re-rolled).

## Storage bank: one region window (Phase 2, v294, 2026-12-04)

The cartridge past 16 MB is nearly full: 0x1000000-0x14FFB48 and 0x1610000-0x1C22FBC hold earlier mod data, Isengard's
region file sits at 0x1C80000-0x1E4679C, leaving ~1.8 MB (one more region) below the GBA's 32 MB limit. So every region
is built for one shared window (0x1C80000 to 0x2000000, 3.5 MB) and the page swaps the region in when the game heads
into it (recomp/page/src/043-regionsjs.html): NEXT 0x030041F8 or LEVEL 0x03004174 names a level of a region whose data
isn't in the window -> write it (only bytes that differ), page copies too (P2 joining builds from them); a 1-player game
holds at the door if the file is still downloading. Link games (2-player, online) get the starting region before they
start and swap the same way without a hold (both GBAs of a link engine share one cartridge; online each page swaps at
the same game moment). Test hook: window.__regionsTest replaces the region list (tools/test region-walk.js INIT_JS,
online-pair.js INIT_JS/ENDPROBE; region-walk BACK=<level> makes the game's own level change back). Test: a stand-in
region of zeros for level 57 swaps in on entering Orthanc and Isengard swaps back on returning, cartridge bytes checked,
in 1-player, 2-player and online (hashes equal). Known limit: a door straight from one region into another swaps while
the old map may still be drawn for the ~17 frames before the load, under the region banner; online that could read
different collision for those frames, so region-to-region doors need a frame-exact swap when the first one is built.

## Landmark layers as a pattern (Phase 2, v295, 2026-12-04)

tools/region/landmark.py (general form of tools/region/orthanc/layer.py: picture, block, offsets, shadow base/foot/lean/
fade/strength from a config, tools/region/isengard.orthanc.json) reproduces the v247 Orthanc layer exactly from the
region it was built on (reg/isen10). The recipe's new `landmarks` step builds it from today's ground instead (only the
ground samples and a few shadow pixels differ; placement score at Orthanc 23.3 vs 25.4 before, picture the same).
The page module (recomp/page/src/026) now draws a LANDMARKS list (window.__landmarks = each one's debug; __orthancDbg =
the first); tools/page/landmarks.py writes the list. v295: update tests all PASS, built ROM identical.

## Fangorn, the second region, and the first door between regions (Phase 3, v296, 2026-12-04)

- The four Entwood levels (Clearing 37, Copse 38, Entwash 39, Campsite 36, tileset 0x88D150C) don't fit one tile-set
  band together (the Entwash alone uses 939 of the 944 lower tiles), so they stand as a stair, each in its own band:
  Clearing in the south-west by Isengard's east pass, Campsite at the north-east eaves. Slot 37 holds the region.
- Entwood tiles: the empty tile is 40 and grass is 0 (tools/join/cells.py SWAP swaps them so the tools' blank stays 0);
  grass walk bytes carry bit 3 (raised), so walls are `(c & 7) in (1, 2)`. The 4 levels together use 1448 distinct
  walk defs (limit 1024): pack.py 'walk_mask' keeps one def per wall shape and only flag bits differ in the rest.
- The big-map camera is not clamped at the region's edge: past it the level backdrop shows (water in the Entwood), so
  walkable ground keeps ~300 px from the map edges.
- Storage window in two halves (v296): Isengard at 0x1C80000 (up to 2 MB), Fangorn at 0x1E80000 (up to 1.5 MB). A half
  is only rewritten while the game is in a region of the other half, so no write can land on a frame where the game
  reads it: this is the frame-exact swap the v294 note asked for, with no engine change. bm_frame reads its BMP2 table
  at 0x09C80000 only, so the page writes one merged table there (Isengard's file keeps room for 32 zones). The
  cartridge buffer is now 0x2000000 long. Link games (2-player, online) wait for every region before they start.
- Door records between regions: type 3 record with the target level and entry, the 0x12 marker beside it, both in
  object group 0 (pack PACK.json 'doors'); arrivals are new entries (both players, the second 24 px right).

## Fangorn through the art method (v297, 2026-12-04)

- Layout: the v296 wood was mostly open lawn between the levels. region.py `patches` -0.35 (about two thirds forest floor
  with groves), `tone_clean` 1 (no earth specks or grass holes of a cell or two), `grass_keep` [x, y, r(, r_out)] (layout
  px) keeps a glade's grass and lays forest floor round it out to r_out for its ring of trees. Every place is within ~25 s
  (90 px/s) of the next: gate, Clearing, Derndingle, Copse, Wellinghall, Entwash, Treebeard's Hill, Campsite.
- Lore places (forest.py `place` stamps a cut whole, `rings` stands trees round a glade, `arc` [deg, deg] for part of it):
  Derndingle (Entmoot) at region (1750, 4650): grass bowl ringed by Copse trees and bushes; Wellinghall at (3880, 1960):
  L39's bank with a hollow (cut 'all') behind a half ring of Entwash trees; Treebeard's Hill at (6800, 2300): L39's long
  raised ridge (cut 'all' so its grassy lips stay). A cut without 'all' drops every ground tile, which breaks ledges whose
  lips are grass.
- Light: LIGHT_LOOKS group "Fangorn" for level 37 (darker, greener, more vignette and AO). Sound: 025 module's Fangorn
  block (leaves, creaks, the Entwash falls by distance, a rare far "hoom-hom"), window.__fangornSound for tests.
- Size: Fangorn's half holds 1.5 MB; land_near 480 px keeps the file at 1,498,544 bytes (640 px made 1.56 MB).
- build.py: a {CFG:path} config now counts in its step's skip check (it used to be missed, so a region config edit
  rebuilt nothing).
- Online door test: walking two heroes into a door from outside is timing-sensitive (if one game's hero reaches it a
  frame apart, the seam gives up and the game opens its pause menu); put both heroes inside the box in both link games
  (probe writes via _rotk_link_iwram(0/1)) and take one step.

## Helm's Deep, the third region (Phase 3, v298, 2026-12-04)

- Levels 46 (Hornburg, the Fortress) and 47 (Hornburg Valley) as one block (`tools/region/hornburg.py`, the Siege map's
  join: the Valley at tile (162, 60) from the Hornburg, its intact stair copied over the Hornburg's collapsed ones). The
  block leaves open (GA None) the black void above the Deep, the sky bits between merlons, the Valley's dark forest strip,
  the Deep's dark ground more than 14 spots above the wall's stone, plain grass well away from anything else (so neither
  map's grass ends in a straight line) and crumbs under 120 spots. An opened spot must carry GC None too: region.py lays
  a block spot's B tile and collision over the new ground whenever its C8 is not None, so GC 1 there blocked the Coomb.
- Orientation (lore): the Deeping Wall faces down the screen. The Deep and its gorge run up into the White Mountains
  behind it, the Coomb opens south into the Westfold, the Deeping Stream runs out under the wall's culvert down to the
  Isen, which runs down the west edge. The Fords pass opens west from the Isen to the door onto Isengard's south road.
- Storage: second half (0x1E80000), shared with Fangorn. They never border (in lore Fangorn and Helm's Deep don't meet),
  so the only same-half swap is campfire travel between them, which happens during the travel fade. File 497,980 bytes.
- Tile budget: the block alone uses 1,087 lower-layer (A) tiles, over the engine's 1,024, so the zones split it at cell
  row 34 (zones [0, 34], [34, 171], margin 8): 1,003 and 968 A tiles, max_a 1020. Level 46 is not a water-mode level.
- region.py tone options added: 'inside' (polygon, wobbled), 'blobs' [sigma, threshold] (rounded patches), 'paths' (a
  river down a polyline: w, wobble), 'lum' [lo, hi] (tile brightness), plain cells 'water' and 'dark'; rivers are redrawn
  at 8 px with the levels' own bank tiles (`bank_cols`: bank tiles only in the tones' colours). `land_to_edge` takes a
  number of cells (the Fords pass runs 8 cells to the map edge). The 'dark' plain filter drops cells with blue puddle bits.
- A land_poly feature narrower than ~400 px vanishes: region.py blurs the 100 px border grid (sigma 2 squares) before
  sampling it. The Fords pass is 450 px wide for that reason.
- mountains.py: `block_void` (a block's open spots take mountains too: the Hornburg's sky above the Deep), `open_wobble`
  (an open rect's sides wavy, not a ruler line), `min_piece` (rock crumbs under N spots go). Key colour [13, 9] (64, 144,
  128): row 13 is used by no Hornburg tile and that colour is unique in the palette. White Mountains recolour: cool grey
  limestone, a touch of blue.
- Page: the mountain layer module (025) now holds MTN_LAYERS, one entry per region, each drawn only while its level is
  shown; `tools/page/mountains.py MODULE_DIR MTN_DIR LEVEL V --out SITE` sets a region's entry (Isengard's keeps its drop,
  flood and sound; others have `ambience: false`). window.__mountainsDbgs[level] per layer; __mtnView carries the level.
- pack.py: level entries take 'at' (the Valley's (0, 0) inside the Hornburg block), 'drop_off_land' drops records left on
  void or key tiles, and records whose moved position would pass 0xFFFF (scripted sentinels) stay where they are.
- Doors: Helm's Deep's Fords pass has four stacked touch boxes 296 px in from the map edge. **A door's touch box must be
  under 128 px each way**: the game reads w and h as signed bytes, so a 200 px tall box never fires (the first build's
  doors did nothing until split)
  (the camera is not clamped, so the door keeps ~300 px from the edge) -> Isengard entry 4; Isengard's south road end
  below the barricade (unblock [4224, 15944, 4344, 16000]) -> Helm's Deep entry 3 (420, 2280). Campfire: the Valley's
  own fire (0x11 kind 1) at region (5124, 1657), travel id "helmsdeep".

## Helm's Deep through the art method (v299, 2026-12-04)

- Road: a `track` tone (region.py 'paths' with `"redraw": false`, so only cells, no 8 px river redraw) of the levels'
  own darker grass, 120 px wide: from the Hornburg's stair down the Coomb, through the Dike's gap, round the spur's
  foot and over the Fords to the door. The Hornburg tileset has no earth, so trodden grass is the road.
- The Fords' eyot: a 'paths' tone takes `"islands": [[x, y, rx, ry]]` (layout px), dry ground left in the 8 px river.
- stamps.py for a region that is not Isengard: `"tileset_level"` (46) names the ground tileset (tile ids go through
  cells.rom_tiles, so a tileset whose empty tile is not 0 reads right); `"any": 1` lets a piece stand on blocked
  ground (the cave mouth in the Deep); `"debrown"`, `"deyellow"`, `"min_group"` clean Rohan pieces (the dirt strip
  at a wall's foot, dry grass round a stump, pebbles); the step also writes region.png with every piece drawn, which
  the 3D World picture now uses. tools/page/mountains.py carries the layer's vents (smoke) into MTN_LAYERS.
- Rohan's levels (108-114, tileset 0x8a98d5c) paint their ground: empty B tile 49; L110 ground rows 5, 6, 8, 9, 10
  (cliff row 4); L111 ground 5, 6, 8, 9, 10, 11, 13 (wall face 12, courses 4); L113 0, 4, 5, 8, 9, 10 (A row 0 under
  the halls is black void).
- Lore places (helmsdeep.stamps.json): Helm's Dike = L111's stone-faced banks across the Coomb at y ~1950, breached
  at the road, at the Deeping Stream (its culvert) and twice more; burnt farms = L113's hall dimmed and greyed with
  smoke vents (two far apart; the Rohan maps repeat the hall themselves), one burnt to the ground (dead trees, embers);
  the Glittering Caves = L110's cave mouth cut in an arch, greyed, at the head of the Deep. L111's hall with the watch
  tower was tried and dropped: its ground cut leaves holes in the tower and specks round it.
- Light: "Helm's Deep day" look (overcast, no sun, soft shadows, rain 0.55) replaces the Fortress look by day; the
  night look rains 0.85. Rain is a `Rain` uniform in the final light shader (both LIGHT_FINAL strings): slanted
  streaks in two depths, above the HUD only.
- Sound: 025's Helm's Deep block (rain hiss and patter scaled by __rotkLook.Rain, wind gusts, the two rivers by
  distance, thunder every 25-65 s, the Horn of Helm about every 3-4 min at half the chances), window.__helmsSound.

## Edoras, the fourth region: the Rohan heartland (Phase 3, v300, 2026-12-05)

- Scope: Rohan's seven levels (108 Edoras, 109 Edoras Fields, 110 the Gap, 111 Deeping Outskirts, 112 Hills, 113 Plains,
  114 Snowbourne Trail; tileset 0x8a98d5c, palette 0x8aa7ec8) as one heartland 5184 x 10688 px. Dunharrow (30-34) and the
  Dimholt (19-23) use other tilesets, so they become their own regions. No two Rohan levels fit one VRAM tile set (111
  alone loads 966 A / 508 B tiles), so each level has its own zone band (7 zones, max_a 1020).
- Storage: first half (0x1C80000) with Isengard, which Edoras never borders; table_room 32 holds 7 zones x 3 slots.
  File 1,132,736 bytes. Campfire at Edoras (2960, 9722), travel id "rohan".
- Story starts: Eowyn's first chapter starts at 109, Gandalf's second at 113 (path tables at 0x08283030). pack `aliases`
  make 109 and 113 load the region at their own start spot and zone. They use 108's objects: with 109's own objects its
  scripts turn on the BG3 water layer (level entry words 17-18 = 0x082a9374, 0x00010040, the river under the bridges),
  which writes into VRAM A slots 159-222 and shows the ground as see-through. Lost: 109's and 113's own scripts (as with
  Fangorn's merged levels). 108's door to Dunharrow (32) is kept for Eowyn-type heroes, to 128 for Gandalf-type.
- Mountains: key colour [7, 8] (168, 128, 32). Row 14 failed: it is the sky bank the day cycle rewrites for 108, 110-114.
- Doors: Edoras' west pass (x 304-336, four boxes) <-> Helm's Deep's east pass (x 5792, entry 4 at (5660, 4300)).
  Helm's Deep's mountains open [5680, 4060, 6112, 4540] for it. The 2-player door walk needs ~14 s on the cloud machine.
- First pass: the plains between levels are straw with earth patches; terraces, earth edges, level-edge seams and the
  Entwash on the north edge (lore) are for the art pass.

## Dunharrow, the fifth region (Phase 3, v306, 2026-12-05)
- Scope: the four Dunharrow levels on one tile set (0x088AB7C4, empty tile 4): 32 Hills (Harrowdale, base and slot),
  34 Plateau (the Stair of the Hold, Pukel-men stones), 30 Camps (the Firienfeld muster), 31 Campsite (the Dimholt).
  No two fit one VRAM set, so each has its own band of rows (zones), a stair south-east up into the White Mountains.
  Aragorn's and Eowyn's second chapters walk 32, 34, 30, 31: the old doors between them are gone (walked).
- Built from a ROM copy with the page's lore palettes (tools/region/lore_rom.py): with the ROM's purple palette no tile
  passes the tone tests. Tones: green meadow (`gr`, mean g - r), trodden track (the old road between the levels).
- Storage: second half (0x1E80000) with Fangorn and Helm's Deep; Dunharrow borders only Edoras (first half).
  File 556,756 bytes. Slot 31 is an alias (the Hollow's doors lead to 31): it opens the region at the Campsite.
- Plateau's sky past its top edge: block `void_sky` makes those spots the void and mountains `block_void` raises a crag
  there (the sky tiles use the sky bank's colour, which the shore pass took for water: a lake).
- Mountains key [11, 2] (88, 96, 56): row 11 is level 34's sky bank, unused by the four levels' tiles; slot 32 has no sky.
- Doors: north pass (x 472-1272, y 362) -> 108 entry 0 (Edoras' start, beside its door to 32); Edoras' own door
  (Edoras region (3088, 9614)) -> 32 entry 0 (the Hills' west end). Kept: Camps -> 35 River Crossing (scripted, story
  variants 4-7), Campsite -> 125 Foothills / 23 Road. Campfire at the Campsite fire (4818, 5517), travel id "dunharrow".
- Script ops added (level_scripts.py): 24 xy, 38 obj, 57 counter compare (gs [7]/[9]); 58, 59, 67 safe.
- Art pass v307 (2026-12-06): the region's main ground is now the levels' own straw (tone `straw`, gr [-14, -5], lum
  [110, 150]), so a level's straw edge runs on into straw instead of ending in a pale frame; green meadow comes in broad
  ragged patches (`blobs` [8, 0.2, 0.45, 5]: sigma, threshold, finer noise for a ragged outline, cells kept off the
  levels) and next to a level whose edge is green (`near_follow`). The tone band is 8 spots wide, smoothed over 6
  (`band_w`, `band_sm`), so the patches' edges curve instead of following the 32 px cells.
- The Plateau sits in the mountainside: `void_polys` (cell-exact, past the smoothed outline) cut the land beside its
  west and east sides, mountains `bite` lets the rock into its outer 1-10 spots (wobbly), so its terrace cliffs run into
  the rock; the crag above it joins the east mountains. The west spur stops above the Plateau's foot: the level's own
  terraces don't join its top to its bottom, so the way round it (river meadow, then south) must stay open (walkcheck).
  The road up the Stair goes round the crag's west end; mountains `clear_tones` ["track"] keeps rock off the tracks.
- Mountains: `terrace` [26, 10] + `terrace_max` 60 (tiers only near the valley; the gaps show the straw track, bright
  stripes on grey); `edge_shift` 8 (the edge wobble seldom clips flat on the outline: no ruler lines); `open_wobble`
  14; `fill_holes` 600 (pits in the rock); `no_lone_rock` (a rock piece holding no void is a lump in the field);
  `bank_holes` 8 (single void spots the river banks left seeded rock lumps: they become river); `block_void` takes a
  list of block names (the Hills' see-through river is not sky).
- The Hills' own river runs along its north edge and out along its south edge: the edge cleanup ('clean') cut it into
  strips, so the Hills clean only 'ew', and two short rivers with `margin` 0 lie along those reaches outside the level,
  so the level's water meets the Snowbourne with no bank between.
- zonefit `rim_swappable`: a block's spots the region tool redrew (straw lips on its rim) may be swapped like new ground
  (the redrawn rim pushed zone 0's upper layer past 512 tiles).
- File 651,624 bytes (more tile variety than v306).

## The Dimholt, the sixth region (Phase 3, v308, 2026-12-07)
- Scope: the five Paths of the Dead levels on one tile set (0x08862070, empty tile 764, added to cells.py SWAP): 23 Road
  (base and slot, the start), 20 Dwimerberg Base, 21 Dwimerberg Mountain, 19 Campsite, 22 Glen with the Dark Door (its
  door to 88 kept). They climb north-west from the Dunharrow road up under the Dwimorberg, one zone each.
- Built from the plain ROM (its own palettes are already the Dimholt's dark greens and greys).
- Storage: first half (0x1C80000, `table_room` 32) with Isengard and Edoras; its only neighbour Dunharrow is in the
  second half. File 721,016 bytes, 5600 x 8096 px.
- Doors: a west pass by the Road (4 boxes at x 3616 from y 6666) -> Dunharrow entry 3 (5150, 5720), and Dunharrow's
  east road (4 boxes at x 5300, y 5560-5940) -> Dimholt entry 3 (3796, 6831). In lore the Dimholt opens off the
  Firienfeld's east side; the old door 31 -> 23 stays as well. Campfire at the Campsite's fire, travel id "dimholt".
- pack_objects merge_scripted: the Campsite keeps its fire in part 0's first group (loaded by every hero), so the fire
  search looks there too.
- Mountains key [4, 1] (32, 48, 16): palette row 4 is used by none of the five levels' tiles.
- Black squares in the rock were void tile-0 spots that no rock covered: mountains `void_rock` turns every void spot that
  is not water or an open rect into rock. Lime specks under the rock came from bright grass tiles: `under_dark` keeps
  only the darkest share of the plain tiles as ground under the rock.
- ridge_ends `ridge_brown`: the Dimholt's cliff faces are warm earth and pale stone, so a tip counts as rock when its
  face is earthy (no leaves, no water); 8 of 16 tips placed.
- Streams: the levels' own streams run off their edges, so three margin-0 rivers carry them on (into the Campsite's
  east edge, out of its south edge, out of the Base's south-west corner); the river water ramp is the levels' teal.
  Block `keep` rects keep the water reaches at the level edges from the edge cleanup (not the bridge ends: that broke
  the walk path).
- Tests 2026-12-07: walks move at all five levels in 1P and 2P; doors both ways in 1P and 2P; Dunharrow's north pass
  still reaches Edoras; online pair at 23.
- Open for an art pass: the Dimholt's black trees (bare open grass now), some cut cliffs at level edges (a fir at the
  Glen's east edge), the blocky track, the straight rock edge beside the Dark Door.
- Art pass v309 (2026-12-07): a `props` step (the five levels' own trees, firs and skull-marked stones) and a `forest`
  step with no deep wood: `forest.py` without `walk` treats all ground as open, groves `walkable_only` (plain walkable
  ground, never rock), per-pass `tones` and `area`, pass `p` (spots tried at random, so trees stand in no rows), and
  `keep_heights`. Passes in order: standing stones (first: they need upper-layer tiles, and the trees fill each zone's
  512 upper tiles), the black firs before the Dark Door (area round the Glen), clumps on the dark grass, lone trees.
  The dark grass (`shade` blobs threshold -0.15) now covers about half the open ground. `place` stands a fir in front
  of 7 cliff ends that a level's edge cuts where ridge_ends found no tip (a looser tip cost gave blocky columns).
  File 760,000 bytes.

## Anórien, the seventh region (Phase 3, v311, 2026-12-09)
- Scope (lore): the West and East Beacon (levels 90 and 91, tile set 0x08A367F8; 92 Minas Entrance shares the tile set
  but stays with the Pelennor) on the plains of Anórien under the White Mountains' northern spurs, the Great West Road
  running below them from Rohan toward the Pelennor. One zone (A 710 / B 121 tiles). Story: Gandalf's fourth chapter
  (97 West Fields > 105 > 103 Fork > 90 > 91 > 95 North Fields). Slot 90; alias 91 (the Fork's door into the East
  Beacon opens the region at its own entry).
- Storage: second half (0x1E80000) with Fangorn, Helm's Deep and Dunharrow; its neighbour Edoras is in the first half.
  File 300,916 bytes, 5088 x 2816 px.
- Doors: Anorien's west road end (4 boxes at x 304, y 1530-1870) -> Edoras entry 5; Edoras' new east pass (4 boxes at
  x 4880, y 6260-6620) -> Anorien entry 3 (420, 1692). Edoras gets `land_polys` (a tongue of land to its east edge:
  unlike land_poly it keeps the region's size, so the cells above stay the same; the ground rows below are re-rolled
  with the same look), a track from the Hills road east, and mountains `open` [4950,6340,5184,6620]. The beacon levels'
  own doors (90 -> 103 / 95, 91 -> 103 / 95) are kept; they sit in scripted groups (90: group 1 and 13), so they open
  when the story says, as in the game.
- level_scripts: record types 0x1C and 0x20 (the beacons' 12-byte records) have (group, script) at byte 10.
- Pack "wall shapes 2755": the new ground's tiles took their voted collisions, mostly blocked specks: region.py
  `ground_walkable` clears the wall bits of plain new ground (152 shapes after).
- Ground look: the plain straw (`gr` [-30,-12], `lum` [112,160], top 20 cells) without the grid of grey pebbles and
  pale bars (`specks` warm_lo 15, lum_hi 185, n 2); the road is the hills' cobbled earth (top 40, `lum` [62,105]);
  `pale_clean` 40 swaps 496 flat stone tiles (the stairs' wall tops) that the edge passes put along the road.
  A `props` + `forest` step scatters 44 of the hills' own loose stones on the straw, off the road, entries and doors.
- Mountains: key [7, 3] (rows 7 and 8 are unused by the two levels), `block_void` round both hills, `void_rock`.
- Tests 2026-12-09: walks move at both hills and along the road in 1P and 2P; road doors both ways in 1P and 2P;
  slot 91 opens the region at the East Beacon; online pair at 90 in sync; walkcheck ALL OK for both regions.
- Open: the levels' bottom edges are cut flat where the stone ramps meet the plain.

## Mindolluin, the eighth region: the first of Minas Tirith and the Pelennor (Phase 3, v312, 2026-12-10)
- Plan row 6 split by tile set, one region per set (like Rohan's three): the city (69 Gates, 71 Streets, 72 Tier Four,
  73 Tier Three; 63 Court, 67 Tomb, 68 Denethor have their own sets), Pelennor A (93-98, 0x08A49360: the battle fields
  and the Witch King) and Pelennor B (99-107, 0x08A688FC). 92 Minas Entrance shares the beacons' set.
- This region (lore): the slopes of Mindolluin north-west of the city, where the Great West Road comes down from
  Anórien: 100 Campsite (campfire) and 103 Fork by the road, 105 Mt. Mindolluin's climb, 107 Outpost and 102 Footpath
  down toward the city. Pelennor B's battle levels (99, 101, 104, 106) come later. One VRAM zone per level, the Fork and
  Mindolluin sharing a band. Slot 103; aliases 105, 100, 107 (their story doors open the region at their entries).
- Storage: first half (0x1C80000, table_room 32); its neighbour Anórien is second half. File 985,584 bytes,
  6016 x 7104 px. Recipe JSONs from `mindolluin_gen.py` (gen, build, gen again if the origin cell or H moved).
- Doors: 3 boxes at the north edge (x ~4500, y 280) -> Anórien entry 4; Anórien's new east road end (4 boxes at
  x 4752, y 1480-1880) -> Mindolluin entry 3 (4260+, 420+ facing south). Story doors in, kept: 97 -> 105,
  95 -> 100, 25 Docks -> 107.
- Fixes on the way: cells.py SWAP for 0x08A688FC (empty tile 994); level_scripts.py 0x22 and 0x25 were commented out
  (Anórien never hit them), 0x18 and 0x23 added (byte guesses: 105's records are all zero there);
  pack_objects.py `campfire_entry` (the Campsite's entry 2 is a real door: the fire takes entry 5).
- Art: straw tone `specks` now also drop dark (`lum_lo`), reddish (`red_hi`) and pale pink (`blue_hi`) tiles; earth
  and track tones `warm` [0, 50] (the set's one golden straw-edge tile striped the road). mountains.py `rock_fill`
  [r, g, b, depth]: rock gaps deeper than depth spots from its edge take the stone's shadow colour, since the golden
  earth under the rock showed through as yellow dots. region.py `TONE_DUMP=dir` saves each tone's tiles as a picture.
  Forest: the levels' golden trees in clumps and their boulders on the open slopes, off the tracks.
- Tests 2026-12-10: 1P/2P walks, Anórien <-> Mindolluin road doors both ways 1P and 2P, story doors from 97, 95 and
  25 land at their entries, online pair at 103 in sync, update suite all 6 PASS, walkcheck ALL OK.
- Open: the rock's edge against the plain is stepped at the 8 px tile grid (same as earlier regions); the middle of the
  slopes is wide open straw (room for camps and enemies later).

## The Pelennor Fields, the ninth region (Phase 3, v313, 2026-12-10)
- Scope: the six battle-field levels of the first Pelennor tile set (0x08A49360, empty tile 143 in cells.py SWAP):
  97 West Fields (slot), 95 North Fields, 94 Fall of the Rohirrim, 93 Edge, 98 Witch King, 96 Hidden Plains. The four
  camp levels of the second set (99 Mumakil Attack, 101 Theoden's Charge, 104 Haradrim Camp, 106 Mumakil Camp) come
  next as their own region: cells.load reads one tile set and one palette per region, so a region can't mix sets.
- Layout by lore round the field's tracks: North Fields north-east, West Fields west under the city, Fall of the
  Rohirrim mid-field, the Edge south-west, the Witch King's field and the Hidden Plains south. No two levels fit one
  zone (each 640-956 A tiles), so six row bands; a band gap must be at least 17 cells (zones keep 8 rows of margin each
  side, or a zone counts its neighbours' tiles: West Fields came to 1134). `pelennor_gen.py` stretches the gaps (Y()).
- Storage second half (0x1E80000). File 994,880 bytes, 6816 x 7712 px. Aliases 93, 95, 94, 96, 98 open the region
  at each level's entry 0 (96 a little below it: its entry sits on the top edge). `walked` leaves out 98, so the Fall
  of the Rohirrim's door into the Witch King's field and his field's exit after the boss stay as in the game.
- Doors: the west road (3 boxes x 456, y 2374-2674) -> Mindolluin entry 4; Mindolluin's Footpath road end (2 boxes at
  x 3346, y 6886-7086) -> Pelennor entry 3 (676, 2524). Kept story doors: 97 -> 105, 95 -> 100, 93 -> 104, 96 -> 106.
  The battle levels' exits are shut until the fight is won, so their story doors into the fields can't be walked in
  the headless tests; each alias slot loads the region at its own field instead.
- level_scripts: record 0x2F safe (bytes 9-10 always 0), 0x28 (only the Witch King: group 5, script 13 at byte 9),
  script op 53 (group, item) at 4 (19 uses, mostly boss levels), op 54 has no arguments.
- Art: ground is the levels' trampled battlefield earth (`field`, 27 tiles), smaller straw patches, darker trodden
  earth as track cells (`redraw` false: the redrawn edges scattered straw and pebble bits). New tone option
  `max_tiles` (the N tiles the levels use most). Forest: 68 grey boulders and 8 pieces of battle litter; the West Fields'
  and the Edge's zones are full (1019 A tiles), so fallen mumakil and trees found no room.
- Tests 2026-12-10: road doors both ways 1P and 2P, 2P walks at every field, each alias loads its field, online pair at
  97 in sync, update suite, walkcheck ALL OK.
- Open: the field ground is the game's own brick-like earth, so wide stretches look regular; the middle is open field
  (room for enemies later).
- v314 (2026-12-11, Jordan "Add more memory"): the fallen mumakil were not short of memory: forest.py's `gap` is in
  8 px spots, and v313's px-sized gaps (80-1100 "px" = 640-8800 px) kept nearly every spot too close to an earlier
  foot. With spot gaps (mumakil first, 120-170; trees 40-80; boulders 22-44; litter 16-34): 17 fallen mumakil, 46
  trees, 120 boulders, 70 pieces of litter. Their tiles span many zones, and pack.py's greedy slot colouring then left
  gaps (a tile has one slot in every zone it shows in; slots 1036 > 1020 with sets of 1019). New pack option
  `slot_order: "search"`: most-shared tiles first, ties in a seeded shuffle, first order that fits (seed 0 here), and
  forest option `forest_max_a` (970) keeps the props from filling a zone to the last slot. The GBA's own limit (1024
  tile numbers per layer per zone) stays. File 1,008,176 bytes.

## The Pelennor camps, the tenth region (Phase 3, v315, 2026-12-11)

- Levels of the second Pelennor tile set (0x08A688FC) that Mindolluin left: 101 Théoden's Charge (north), 99 the
  Mumakil Attack (slot), 106 the Mumakil Camp, 104 the Haradrim Camp (south), one row band and VRAM zone each, laid out
  by `camps_gen.py` east of the Pelennor Fields. Storage first half (0x1C80000, table_room 32): its only neighbour, the
  Pelennor Fields, is in the second half. `walked` [104, 106, 101]: 99 is left out, so Théoden's Charge keeps its
  chapter-end door into the Mumakil Attack. Doors kept as in the game: 99 -> 94, 104 -> 96, 106 -> 100. Aliases 101,
  104 and 106 open the region at each level's start. File 793,444 bytes.
- Roads: the west road (the Pelennor's new east road, entry 3 here, entry 4 there) to the Mumakil Attack, then north to
  Théoden's Charge and south past the Mumakil Camp to the Haradrim Camp. The Pelennor Fields were rebuilt with the east
  road (a branch off the Rohirrim's road, poly widened east to 7,104 px, mountains open there); its level offsets are
  unchanged. Script record 0x2A: second xy at byte 8, (group, script) at 16.
- Memory: Théoden's Charge and the Haradrim Camp alone use 1,018 A tiles each, and they share some 250 tiles that the
  Mumakil Camp between them lacks. One slot per tile across all zones then needs 1,041 slots (the least any order
  gives, checked by hand: the tiles shown in zones 0, 1 and 2 and those in 0, 1 and 3 can't share). New pack option
  `split_far`: a tile shown in zones that aren't neighbours gets one copy per run of neighbouring zones (same pixels,
  key ('dup', tile, zone)); every tile's zones are then one run, and the zone-order greedy colouring needs no more
  slots than the fullest zone (1,019). New zonefit option `fit_max_a` (unused in the end).
- Ground: straw from the levels with patches of the trodden grey-brown earth (the Mumakil Attack's own worn band, the
  track's tiles). The track's redraw dried every spot holding a track tile back to straw, which wiped the patches: the
  track has `dry_own` now. Region option `near_follow` takes [lo, hi, warm_lo, warm_hi] and drops one-tile streaks, so
  a level's earth that runs to its edge runs on as earth, but a bank's dark foot does not. The rock gaps take the track
  earth only (`under_tone`).
- Props from the levels' own sheet: the fallen mumak and heaps of fallen Southrons and horses on the earth (their own
  ground is earth), boulders split by their own ground (straw ones in the straw, earth ones on the earth: in the straw
  the earth ones showed a dark square), golden trees, litter. 10 dead, 41 trees, 62 boulders, 29 litter; the south two
  zones are full (1,011 and 1,019), so the props are in the north half. forest_max_a 1012.
- The 3D World picture is made from the mountains step, before the props; tools/region/render_pkl.py draws a
  region.pkl with its props.
- Open: the levels' pale orange straw ends in a straight line at some block edges (the region straw is the yellow one).

## Minas Tirith, the eleventh region (Phase 3, v316, 2026-12-11)

- Levels of the city tile set (0x089AD5BC, empty tile 26): 69 the Gates (slot, the Great Gate's courtyard), 73 Tier
  Three, 72 Tier Four and 71 the Streets, Gandalf's chapter in order (69 > 73 > 72 > 71 > 63). 63, 67 and 68 have tile
  sets of their own and stay as they are. One row band and VRAM zone each, laid out by `city_gen.py` as a stair climbing
  north. Storage first half (0x1C80000): its only neighbour, the Pelennor Fields, is in the second. File 462,676 bytes,
  3,488 x 7,392 px.
- The levels are walled: each tier is open only at its gates and a few side openings (survey: 69 E and S, 73 W and E,
  72 W and E, 71 W). Paved streets run from opening to opening through the hill (`land_polys` rectangles round each
  street inside a `void_polys` box), so the tiers join on foot; every level's own gate door is kept (`walked` empty), so
  the story still goes gate to gate. Aliases 73, 72, 71 open the region at each tier's start. Script op 60 (8 bytes,
  only in 69) added after a scan of the whole game.
- Ground: one tone, the city's own pale flagstones (grass=1 with lum 140-235). The stair steps were plain walkable
  ground too and showed up in the streets: tone option `not_ids` leaves tiles out by id.
- Stone between the tiers: the mountains layer recoloured to Mindolluin's pale stone in the city's wall colours, a
  step darker than the paving. Roofs and towers are drawn in layer B over empty layer A spots, so `void_b` (void only
  when B is empty too) keeps the rock off them. The walls' stepped tops have see-through pixels that showed the game's
  blue backdrop against the rock: `rock_under` puts a key tile in layer A under such an edge piece (moving it up to B
  when B is free), so the rock runs on under it (72 pieces). walkcheck now counts a spot with only layer B as walkable.
- Props from the levels' own sheet: fallen orcs and a few weeds along the streets (the siege's aftermath).
- The Pelennor Fields were rebuilt (v316) with a road north off the west road to the region's top edge: door boxes
  there -> 69 entry 3 (the gate road's south end); the city's gate road door -> 97 entry 5 (906, 1156), facing south.
  File 1,024,424 bytes, level offsets unchanged.
- Small leftover: a few backdrop pixels where a roof corner and a tower overlap in both layers (71's top edge).

## The Anduin, the twelfth region (Phase 3, v317, 2026-12-11)

- The game has no Osgiliath levels: its river levels are the Corsair ones on the Anduin near Pelargir, which share one
  tile set (0x087F5A50, empty tile 0): 2 Corsair Camp (slot, where Aragorn's chapter after the Paths of the Dead
  starts), 3 Corsair Chase, 0 Anduin Banks (islands and covered bridges across the river) and 1 the Campsite. The Docks
  (24, 25) and the Corsair flagship (14, 15) have tile sets of their own and stay story doors (the Campsite's door to
  24). Levels 64, 65, 66 and 70 also use the city set: Minas Tirith variants that no chapter loads.
- Layout by lore, built by `anduin_gen.py`: the Anduin runs west to east through the Banks (river pieces either side,
  1,560 px wide, page-drawn water); the Campsite stands on the north bank, the Chase and the Camp on the south bank
  (Pelargir's side). Paths of the levels' own cobbles join the landings. Each level is its own VRAM zone (A 762, 510,
  752, 715 tiles; any pair but 1+2 and 1+3 is over 512 B tiles). Storage first half. File 703,700 bytes, 5,408 x 6,720 px.
- The Banks (level 0) are walked into on the south bank's road, not through the Chase's story door: the game writes
  level 0 to its next-level byte for the story screens too, so the page cannot tell a door into slot 0 from a door to
  the story screens (and at start-up both level bytes are 0). No alias 0; the region is loaded as 2, 3 and 1 only. A
  save made in the standalone level 0 still loads the game's own Banks map (slot 0 is not in the region table).
- Ground: the levels' own green grass (the 48 tiles they use most), darker grass patches holding stands of the levels'
  tall autumn trees and orange shrubs, lone trees and shrubs on the open grass. Shore lips skip tiles brighter than
  `shore_lum_hi` 215 (bits of the white boulders). Mountains option `quiet_block_void`: a level's own see-through
  spots (its channels) seed no rock on the grass outside it (a lump of rock had grown on the grass by the Camp's top
  pond, 16 spots from a one-spot hole inside the level). The Camp's top edge cut its wood of tall trunks (their crowns
  were above the level's screen): the trunks and stumps are cleared to new grass (block `clear`, one column rect each
  for a ragged edge) and two of the levels' own tall trees (forest `place`) stand there.
- New script records/ops after a scan of the whole game: record 0x1E (group, script at bytes 10-11; 77 in the game)
  and op 27 (4 bytes, 2 uses: 00 ff nn ff, the players).
- River water: Isengard's ripples (maps/x/M51w.png) recoloured along the Banks' own turquoise (story-map picture of
  level 0: dark (24, 99, 123), light (115, 198, 189)), `water_tone` [1, 1] (no page greying). The game's own river is
  a 64 x 192 px repeat, too big for the page's 32 px water tile, so only its colours are used.
- Doors: the Anduin's north road (boxes x 1746-2046, y 226) -> 97 entry 6; the Pelennor's new south road (off the
  Hidden Plains road, out through a tongue in the Rammas outline; boxes x 3106-3406, y 7544) -> 2 entry 3 (1896, 366)
  facing south; Pelennor arrival 6 at (3246, 7436) facing north. The Pelennor grew to 7,104 x 7,904 px (1,042,008
  bytes); `pelennor_gen.py` reads its height from `PKH` (the work dir's ground pkl). Campfire: the Campsite's fire is
  the region's fireside entry 2 (1237, 1177).

## Zone table order (v318, 2026-12-12)

- bm_frame only looks up entries whose level is the one the game is in (one per zone of that slot), but the merged
  table at 0x09C80000 has room for 32 entries (the first-half file's `table_room`), and two regions can hold more: the
  Pelennor alone has 36 (six zones for each of its six slots). The page cut the list at 32 with the first half's
  entries first, so with any first-half region in, the Pelennor's last slots (Éowyn's 94, 96, 98) lost some or all of
  their entries, and walking out of the arrival band kept the arrival band's tile set (garbled fences and black squares
  in the West Fields as slot 98). regions.js now puts the entries of the level the game is heading for and the one it
  is in first, and writes the table again whenever those two change (only the bytes that differ).

## White Mountains, the thirteenth region (v319, 2026-12-12)

- Plan row 8 ("Pelargir and the south"): the eight levels of the White Mountains tile set (0x08AEF2BC, empty tile 694):
  Gandalf's 128 Hidden Trail > 126 Narrow Pass > 122 Approach > 123 Campsite and Éowyn's 125 Foothills > 129 Storm >
  [48 Ice Caves] > 124 Edge > 127 SE Mountains' Edge > 123. Five row bands (one VRAM zone each), slot 123 (first storage
  half), aliases 128 / 125 / 124 (the Edoras door, the Dunharrow door, the Ice Caves' way out). 7,104 x 7,616 px.
  Built by `tools/region/whitemts_gen.py` (writes whitemts.*.json; run, build, run again, build again).
- Snow: plain_cell's `snow` test (bright cells, few dark spots, little blue) picks the levels' own snow; the meadows at
  128's, 125's and 123's feet take their green (`inside` polygons with ragged edges, from each level's own grass rows).
- Valleys, not a plain: region `land_paths` (land only near the ways' polylines; the rest is peaks), void strips
  beside each level side but its openings (the ridges run on), flared pockets at the openings, and level `unframe`
  (opens the level's own outer collision wall where the spot inside is walkable: the levels' frames closed every side).
- Mountains: `terrace_rows` (wavy snow ledges in the rock, not contour rings), WM rock palette one step lighter,
  `open` mouths at each opening that reach 56 px into the level with `open_wobble` 5 (more opens holes in a mouth's
  middle), `open_land_only` (a mouth keeps rock off land only, so no backdrop shows in its void) and
  `open_keeps_block_void` (a level's sky spots inside a mouth still take rock). Block `void_ids` voids the Narrow Pass's
  black abyss (tile 293) past a ragged band and the Storm's painted dusk (by colour).
- pack_objects: split_far's ('dup', ...) tiles counted as blocked in merge_scripted (the campfire entry failed).
- **A story door's touch box is big**: the Campsite's three stacked exits (to 2, 93, 92, one per story step) at level
  (477, 269) with w 30 / h 90 fired from level y 232 and 332 and from x 512: they cover its whole east opening. A road
  in there threw anyone walking in from the Pelennor straight to Pelargir. New pack option `move_doors`
  {level: [x, y, w, h]} moves a level's remaining doors (and their 0x12 markers) together: they sit in the Campsite's
  south notch (level 256, 404). The road comes in along the top of the east opening.
- Doors: the east road (boxes x 6796, y 7058-7358) -> 97 entry 7; the Pelennor's new west road (off the Edge, boxes
  x 156, y 4950-5250) -> 123 entry 3 (6596, 7208) facing west. Pelennor arrival 7 at (316, 5100) facing east; its
  road stops at the Edge's side (drawn into the level it cut holes in the level's ground). Pelennor 1,049,440 bytes.
- Tests: walkcheck both regions, 2P walks on four levels, doors both ways 1P + 2P, walking on into the Campsite,
  the moved story door, 1P alias loads 128/125/124, online pair at 123, update suite 6/6.
- Left: 8 px stair steps on rock edges; the Pelennor's west road shows its trodden-earth patches on the open field.

## Morgul Vale, the fourteenth region (v320, 2026-12-12)

- Plan row 9 ("Minas Morgul and Cirith Ungol") is two regions, one per tile set. This one is the Morgul set
  (0x089E66D8): 79 Vale > 76 Crossroads > 78 Minas Morgul > 77 Gate > [89 Secret Cave] > 74 Bridge > 80 Valley >
  75 Campsite (slot). Five row bands, second storage half (0x1E80000), aliases 79 (Frodo's start) and 74 (the Secret
  Cave's way out). Walked: 76, 78, 77, 80, 75. 7,104 x 7,840 px. Built by `tools/region/morgul_gen.py`.
- **The levels have invisible edge walls**: collision 1/2 along the map edge even where the paving runs on. The region
  option `walkfix` (rects in region px) clears it on plain ground; the gen puts a strip 112 px deep inside and
  16 px outside each opening. Road ends get square approach points (260 px straight out), or the void strips beside
  each level side cut the gorge mouth.
- **The Gate's east "opening" is a mine door**, and the Gate's mines teleport inside the level ((3856, 709) lands at
  (2733, 207)): game behaviour, kept. The Gate's road forks to the Bridge instead. The Secret Cave door (77 -> 89)
  does not fire with the test save in the original level either (story-gated).
- **Level 75's back layer**: entry words 17-18 draw a 32 x 32 map in sky palette row 11 over VRAM tile slots, which in
  the region hold region tiles: orange/yellow junk over the water. New pack option `entry_words` {"17": 0, "18": 0}
  sets entry words in the slot's level entry. The water is now the levels' own dark zig-zag.
- **Morgul water is dithered** (32 of 64 pixels see-through), so mountains' bite tore it on straight block edges. New
  mountains `bite_blue`: bite only takes water tiles (bluish mean or 16+ see-through pixels) and the bitten spots
  (`_bitw`) are not put back by rock_under. Also `rock_under_reach` (dilation), `rock_under_min` (default 2),
  `rock_under_max` (skip tiles with more see-through pixels) and `under_own_banks` (own tiles kept under rock only from
  these palette banks: the Bridge's bank-8 wood planks showed orange in the rock).
- Pack alias `entries_from` [[level, entry id]] adds a level's own ROM entries (shifted by its level_px) to an alias:
  89's way out lands at 74 entry 1. `campfire_offsets` places the two heroes beside the fire. Tone `one_palette`.
  level_scripts op 40.
- Tests: walkcheck (every road both ways), 2P warps on every level, Stairs door 75 -> 12 in 2P, 1P alias 79 walking
  out of the Vale, 1P alias 74, online pair at 75 in sync, update suite 6/6.
- Left: the Bridge's torch-lit floor squares are the level's own orange; a few blocky rock/stone edges.

## Cirith Ungol, the fifteenth region (v321, 2026-12-12)

- Plan row 9's second half: the Cirith Ungol tile set (0x0881BF60): 12 Stairs > 8 Ledge > 10 Pass > [117 Shelob's Lair] >
  13 Summit > 6 Ambush > 9 Parapet > [5 Tower > 4 Top Room] > 7 Campsite (slot) > [42 Orc Road]. Every level alone
  fills most of a VRAM zone (770-920 A tiles), so seven row bands, one level each: the way climbs north-east up the
  mountain wall in switchbacks, the Parapet at the top, the Campsite below it. First storage half (0x1C80000), aliases
  12 (the Morgul Campsite's door), 10 and 13 (Shelob's Lair's ways out, entries_from 10/1 and 13/2). Walked: 8, 10, 13,
  6, 9. 6816 x 9056 px. Built by `tools/region/cirith_gen.py`.
- The Ambush (6) is Sam's level: pack level `part` 2 (his part has the stair door up to the Parapet; part 1's only door
  is a drop inside the level, 6 -> 6 entry 1, which `walked` would have taken away).
- **Cells drawn once**: the Cirith levels repeat almost no 32 px cell, so walkfix's "walkable elsewhere" test never
  passes. New region option `framefix` (rects): clears the level frame (collision 2) whatever the tiles; the gen puts a
  24 px strip across each opening. The cobbles are cyan-blue, so tone `stone` now takes [lum, dark, green, blue].
- level_scripts: record 0x24 (6, 116, 117: bytes 9-10 a group/script, as 0x25) and op 10 (one byte, no references).
- Mountains: `band_out` 900 (the box corners were further than 400 spots from land and showed the backdrop); `open`
  rects keep rock off the ledge under the Summit (a strip corner grew a spur across it) and the Stairs' foot through
  the map's bottom border (always rock) to the Morgul door.
- Doors: the Stairs' foot (boxes x 220-520, y 8984) -> 75 entry 3, a new Morgul arrival at (6314, 7358) facing west,
  137 px inside the Campsite's Stairs door (75 -> 12 entry 0, which lands at the Stairs' foot). Shelob's Lair
  (10 -> 117, 13 -> 117), the Tower (9 -> 5) and the Orc Road (7 -> 42) stay story doors; with the test save none of them
  fires in the original levels either.
- Tests: walkcheck (every road), 2P warps, Morgul <-> Stairs doors both ways (2P), story doors as in the original, 1P
  alias loads 12/10/13, online pair at 7 in sync, update suite 6/6.
- Left: the Campsite's piece of the Tower's wall stands in the rock (the Tower's Parapet is up the road, not above it).

## Gorgoroth, the sixteenth region (v322, 2026-12-12)

- Plan row 10 starts with the Gorgoroth tile set (0x088EE738): [7 Cirith Campsite] > 42 Orc Road > 43 Plains > 41 Hills >
  40 Campsite (slot) > [27 Foot of Mount Doom]. Four row bands (the Plains with the Hills took 1132 A tiles with the ash
  and rock round them), second storage half (0x1E80000, Cirith Ungol is in the first), alias 42 (the Cirith Campsite's
  Orc Road door). Walked: 43, 41, 40. 7808 x 5504 px. Built by `tools/region/gorgoroth_gen.py`.
- An open plain of ash, not gorges: no land_paths, so all the land inside the box is plain; rock ridges (void strips)
  run along each level's sides but its openings and hide where its cones, walls and black sky end.
- Rock colour: the mountain layer's rock source is always the Cirith Ungol crags (palette row 3, blue-grey); mountains
  `recolour` gives each index the ash's hue at the same lightness (the Plains' mean colour 108, 97, 87).
- The levels' own pits, cones, rocks and a rare blue crystal (props picked by colour from the props sheet) stand on the
  plain, far apart.
- level_scripts: record 0x1B (99 in the game: bytes 9-10 a group/script, as 0x24).
- Doors: the Orc Road's west stub (boxes x 344, y 978-1278) -> 7 entry 3, a new Cirith Ungol arrival at (4398, 1748)
  facing east. The Cirith Campsite's own Orc Road door (7 -> 42) and the Campsite's door to the Foot of Mount Doom
  (40 -> 27) are story doors; the first does not fire with the test save in the original level either.
- Tests: walkcheck, 2P warps, Gorgoroth -> Cirith door (2P), 1P alias 42 (the Orc Road disguise scene), online pair at
  40 in sync, update suite 6/6.

## Mount Doom, the seventeenth region (v323, 2026-12-12)

- The Mount Doom tile set (0x08890FE0, empty tile 570: added to `cells.py` SWAP): [40 Gorgoroth Campsite] > 27 Foot >
  29 Slopes > [28 Sammath Naur, story door] > 26 Campsite (slot) > [18 Tunnel, the Crack]. The Campsite is only reached
  through the Sammath Naur in the story, so it sits on a ledge walled off by rock above the Slopes (outside the land
  polygon); the Foot and the Slopes are joined by an ash way (27 -> 29 walked). Alias 27 (the Gorgoroth Campsite's
  door), first storage half (0x1C80000, Gorgoroth is in the second). 3008 x 4480 px, file 282,288. `doom_gen.py`.
- VRAM: the Foot alone uses 1,019 A tiles, so no zone with 8 rows of margin holds it. Pack `margin` 6 (192 px; the wide
  view's hero sits 138 px below its top and 102 above its bottom) and a zone cut through the Foot at its cell row 22
  (976 and 984 A tiles for the level's halves). Bands also need 18 empty cells between levels so margins don't overlap.
- Edges: rock ridges flush with the levels' sides and mountains `bite` (2-9 spots, no `bite_blue`) over the terraces,
  walls and cones the edges cut (standing the ridges off the edges with ash between showed the cut terraces). New
  mountains `bite_keeps_open`: no bite in the `open` rects (the story doors' ways: Slopes east to the Sammath Naur,
  the Campsite's foot to the Crack). New `road_wobble`: the rock beside a road wobbles instead of a ruler's line.
- New region `pad` [l, t, r, b] cells: void (rock) past the bounds; the Campsite's ledge is the land's top, so 8 rows
  of rock go above it (the view showed the backdrop past the map's top).
- Tone `not_ids`: four striped edge tiles left out of the ash. Few props: the zones are full (forest_max_a).
- level_scripts: record 0x30 (27, 58: bytes 9-10 a group/script or 0). Campfire offsets above the fire (its foot is
  the ledge's lower wall).
- Doors: the Foot's west road -> 40 entry 3 (boxes x 380, y 3770-4070; at x 316 the hero, stopped by the border rock
  at 357, never touched them), a new Gorgoroth arrival (6986, 4422) facing west. The Gorgoroth Campsite's door to the
  Foot (40 -> 27) does not fire with the test save, in the original level too (story).
- Tests: walkcheck (story door ways and the Campsite apart), 2P warps, Mount Doom -> Gorgoroth door (2P), 1P alias 27
  at the Foot's entry, online pair at 26 in sync, update suite 6/6.

## The Black Road, the eighteenth region (v324, 2026-12-12)

- The Black Gate tile set (0x08973EBC, empty tile 452: added to `cells.py` SWAP). The host's way: [63 Court of Kings /
  92 Minas Entrance] > 60 North (slot; [61 Waterfall], own set, story door both ways) > 59 Black Road > [58 Black Gate].
  The Black Gate stays its own story level: it has four parts, one per hero (sub table 04 01 03 02 02 01 03 01 03), and
  a region keeps one part per level. 59 walked (60 -> 59 door goes). No campfire in the region (the Waterfall's fire
  stays). First storage half. 3392 x 4672 px, file 323,356. `blackgate_gen.py`.
- Layout: the North (Ithilien) at the bottom left, its south-east way runs round its east side and north into the Black
  Road's foot; the Black Road runs north to the Gate's door. Two bands (the two levels share no rows: together 1,367 A).
  `void_polys` cut the empty fields out of the land box, so the land keeps to the levels and the road.
- Ground: two tones, the Black Road's olive (main) and Ithilien's grass within 9 cells of the North; a `track` tone
  (the North's own grey path) along the road. Rock: Cirith crags recoloured to the levels' dark cliff grey-brown;
  `under_tone` olive with `under_dark` 0.3 (the gaps were lime streaks); `border` 60. Props: the North's trees, the
  Black Road's bare trees and rock heaps (few fit: the land is mostly the road).
- Doors: all story doors kept and working: North -> Waterfall (61) and back (lands at the region's 60 entry 1),
  Black Road top -> Black Gate (58 entry 0). `bite_keeps_open` rects keep them and the North's west entry clear.
- Tests: walkcheck, 2P warps (the Black Road's orcs and camps in place), both Waterfall doors, the Black Gate door,
  1P at the North's entry, online pair at 60 in sync, update suite 6/6.

## The Paths of the Dead, the nineteenth region (v325, 2026-12-12)

- The Paths tile set (0x08A1A398, empty tile 0). Aragorn, Gimli and Legolas's way under the mountain: [22 Glen, the
  Dimholt region] > 88 Grey Vapors > 87 Dark Paths > 85 Black Chasm > 86 Campsite (slot) > [125 Foothills, the White
  Mountains region]. 89 Secret Cave (same set) stays Morgul's story door. 87, 85 and 86 walked (their doors go); 88 is
  an alias (the Glen's door lands at its entry). Second storage half (both neighbours are in the first). 5440 x 4672
  px, file 419,464. `paths_gen.py`.
- Layout: two bands (87 + 85 together pass a zone, 1,110 A): the Vapors and the Dark Paths above, the Chasm and the
  Campsite below; the way runs down and east, deeper under the mountain. Land is only tunnels along the ways
  (`land_paths`, 200 px: at 150 the 100 px own grid's smoothing left the long tunnel 128 px wide and the rock shut it).
  `pad` 10 cells all round: the map's border rock never covers a level.
- Rock: grown from the four cave levels' own roof (palette 13) on their sandy floor (palette 10), not from the Cirith
  crags: the region's rock is the caves' own. New `mountains.py` options: `rock_pal` may list rows; `rock_dark` (a tile
  with more than that share of light pixels, or deep in the rock with the floor showing through, takes a dark roof
  tile: the roof's pale pillar and ledge bits read as specks alone); `rock_fill` + `rock_fill_floor` (the gaps take the
  roof's darkest brown, depth counted from the region's floor only, so by a level's mist the gaps are not sand);
  `seam_rock` (where the tunnel floor runs beside a level's own wall at its edge, the wall goes on over the floor,
  wobbly; the floor straight out from the level's walkable edge stays clear); `bite_no_walk` (bites take only walls and
  mist: the Grey Vapors' halves join only by paths along its west and east edges); `keep_level_walk` (no rock on any
  spot a level walks, the Chasm's way under its canopy beside the sky included); `bite_keep` (the rects bites keep out
  of, instead of all of `open`). No terraces (a cave roof is one mass). The deep rock matches the levels' own dark
  masses (mean 26,17,15 against 87's 28,18,17).
- Records: 0x1F (133, only in 85-88: x, y, a kind, then (group, script) at 9 like 0x1B), 0x2B and 0x2E (settings, no
  references; 0x2E rows of points along the Chasm's lip and the Vapors' ledges).
- Doors: the Glen -> Grey Vapors (lands at (407,453)) and Campsite -> Foothills (lands in the White Mountains region at
  125's arrival) both work; `bite_keep` rects keep their ways and 88's and 86's edge paths. Campfire at (4812,4071),
  the heroes just above it (`campfire_offsets`: the ground below is the spiral's lip).
- Tests: walkcheck (every way joins; no level loses a walkable spot), 2P warps through all four levels and the
  tunnels, 1P alias 88, both story doors, online pair at 86 in sync, update suite 6/6.

## The Mines of Moria, the twentieth region (v326, 2026-12-12)

- The Moria tile set (0x08926AA4, empty tile 3: `cells.py` SWAP). The Fellowship's way through the Dwarrowdelf: 82 Hall
  Top (slot) > [door] 83 Long Stairs > 84 Treasure Hoards > [door] 81 Hall > [story door] 49 Balin's Tomb (four parts,
  one per hero: stays a story level). 84 walked (the Long Stairs' door to it goes: a passage joins the Stairs' east
  opening to the Hoards' west one); 83 and 81 are aliases, so the halls' own doors 82 -> 83 and 84 -> 81 are level
  changes into the region's own slots and land at the halls' entries. First storage half (the Paths are in the
  second). 3968 x 8960 px, file 555,260. `moria_gen.py`.
- Layout: four bands, one hall each (every pair passes a zone: 82 alone is 1,015 of 1,020 A tiles). Borders index 22
  at (37000, 22200), a free stretch of the grid (the outline is its own `land_poly`).
- Rock: the halls draw the solid rock past their walls as one flat colour (16, 0, 0), not as rock tiles. Rock grown
  from the walls' row (15) came out as brick noise, so new `mountains.py` option `rock_solid` [r, g, b]: every rock
  spot is that flat colour. Bites (2-9 spots, blocked spots only) and `seam_rock` give the halls' map edges a ragged
  rock edge; 8 px steps, as the halls' own void edges. `block_void` on 82, 84, 81 (their black past the walls takes
  the rock; else it showed the key colour); not on 83 (its see-through spots are rows under its props: black bars).
- Script op 14 (two uses, both in 83: (group, item) at 4, like 53/60).
- Page: a mountain layer is drawn only for its `level` and `also` slots: `mountains.py --also` must list the aliases.
  v325 missed it (the Paths' 88: no rock when entered from the Glen): fixed in v326 (`--also 88`).
- Tests: walkcheck (the passage joins), 2P warps through all four halls, doors 82 -> 83 and 84 -> 81 land at the
  aliases' entries with the rock drawn, 1P at alias 81, online pair at 82 in sync, update suite. The Hall's door to
  Balin's Tomb does not open with the test save (a story door).

## The Harlond, the twenty-first region (v327, 2026-12-13)

- The picture-19 regions left after plan row 11: the Harlond (25), the Anduin Docks (24) and Amon Sûl (121). 25 Minas
  Tirith Docks has its own tile set (0x0888C7C4, empty tile 13: `cells.py` SWAP). Reached by the story from 14 Above
  (the Corsair flagship); its story exit (-> 107, the Outpost) moves to the end of a new road east (pack
  `move_doors`). Second storage half (Mindolluin, the door's neighbour, is in the first). 3072 x 1600 px, file
  105,332. One zone (A 308). `harlond_gen.py`, page script `scratchpad/anor/site15.sh`.
- The moored flagship's hull, cut by the level's top and left edges, its gangway and the pier: block `clear` rows per
  8 px column (`HULL` in the gen, found by a flood over the brown and black cells stopped by grass and pale stone),
  with river `margin` 0 so the cleared spots are water. The obelisks on the shore and the posts standing in the
  void stay. The level's two entries stood on the pier: new pack option `move_entries` {"id.player": [x, y]} (level
  px) puts them on the quay's grass.
- The quay tower's roof and walls are layer B over empty layer A spots: mountains `void_b` keeps them, and new
  `water_under` N gives such pieces within N spots of the river a key tile under them (the river shows through
  their see-through pixels, not the backdrop).
- New mountains `crumbs_river` N: pieces of ground of at most N spots outside the levels left between the hills'
  rock and the river (the far bank's crumbs) become river. `fill_holes` 400 fills a grass pocket in the hills.
- New region option `shore_plain` [tones]: the new shore's lips only from tiles of those tones' colours that are
  mostly straw (the quay's stone edge and the pier's planks drew long grey and brown stripes along the new shore).
- Page water: `tools/region/water.py` must write the mountains dir's `water.png` before `tools/page/mountains.py`, or
  the layer has no `water` and the river is black (first 2P test). The Harlond uses the Anduin's own (v317).
- Banner: levels 24-25 were one "Docks" name; 25 is now "Harlond" (028 REG; 041 height 0.2).
- Tests: walkcheck, 2P warps (quay, fields, road end), 1P arrives on the quay, online pair at 25 in sync, update
  suite. The road-end door does not open during the docks fight with the test save (a story door, as the original's
  east exit; the harness cannot boot the unjoined level to compare).

## Pelargir, the twenty-second region (v330, 2026-12-13)

- 24 Anduin Docks (own tile set 0x088852B0, empty tile 113: `cells.py` SWAP; key palette 4 index 2, no tile uses it),
  named Pelargir (the port where Aragorn takes the Corsair fleet; banner 028 [24,24,"Pelargir"]). Reached by the
  story from the Anduin Campsite's west door (1 -> 24, lands at the level's own entries). Second storage half (the
  Anduin region, the road door's neighbour, is in the first). 1792 x 1088 px, file 100,224. `pelargir_gen.py`, page
  script `scratchpad/anor/site16.sh`.
- The flagship and its gangway (door -> 15 Below, the boarding) stay as drawn. The ship is cut by the level's top and
  left edges, so the level is the region's top-left corner: `land_poly` starts inside the level (bounds are the land's
  minus one cell, or the block's cell when that is smaller), so nothing lies past those edges.
- Edge clean-up (`clean`) is off: on this small level it took the house's lower 64 px and every tree near the edges.
  The two trees each edge cuts are cleared by `clear` rects instead.
- The river follows the level's own black band under the ship and runs on east along the map's top. The 8 px redraw
  left a strip of void between the river and the new ground east of the level, which grew a rock wall: new mountains
  option `void_near_river` N makes void spots within N of the river river too.
- The road's track tone is the level's cobbles (`stone` [80, 0.25, 0.15, 0.1]); the grass/track fringe picked plank
  pieces (brown bits along the road): new region option `bank_no_red` N leaves out edge tiles with any pixel red over
  green by more than N.
- Doors: the road's end (3 stacked boxes) -> level 1 entry 0, the Anduin region's Campsite: 2P and 1P (1P waits for
  the level's opening scene, WAIT 60 s) land in the Anduin region at (1552, 1204).
- Tests: walkcheck, 2P warps (entry, gangway fight with the Corsairs, fields, road), the road door 1P and 2P, online
  pair at 24 in sync, update suite.


## Amon Sûl, the twenty-third region (v331, 2026-12-13)

- 121 Amon Sûl (own tile set 0x08AE5390, empty tile 0, every cell unique; key palette 9 index 1, no tile uses it),
  Weathertop's crown with the ruined ring of the watch-tower. Nothing in the game leads in (a bonus level); its one
  door (-> 0, group 8) is story-gated, opened by the level's scripts. Second storage half (the Anduin region, the
  door's neighbour, is in the first). 1952 x 1888 px, file 111,840. `amonsul_gen.py`, page script
  `scratchpad/anor/site17.sh`. Banner stays 028's [118,121,"Amon Sul"].
- The ring's north third is black sky: `block_void` makes it the hill's rock (Isengard's warm grey recolour),
  `void_b` keeps the arches drawn in layer B over it, `void_rock` fills the sky spots between them. The arches'
  see-through pixels showed the backdrop (blue in the preview, black in the game): new mountains option
  `rock_under_sky` (see the README). Left: a few pixels where an arch's top meets the rock band.
- The ring's sides cut its arches: `bite` [2, 6] (2-9 ate the arches, 1-4 left a ruler-straight edge). Its south
  side is cut open (`clear` spots 33-44 x 80-92, a crystal cluster) for the path; the gap is the only way out.
- Lore (FR I 11): the path wound up from the south-west, from the Road. The slope is the crown's own grey-brown
  earth (`stone` [100, 0.12]) with its loose stones (props 5, 6, 15); the path is its darker cracked earth.
- The story door moved from the ring's south-west corner (where the path now leaves) to the path's end at the
  hill's foot (`move_doors`). It stays shut with the test save (gated by the level's scripts, as in the game).
- Tests: walkcheck ALL OK, 2P warps (ring, arches, gap, slope, foot), 1P at the gap, online pair at 121 in sync,
  update suite.

## The Westfold (level slot 118, v332, 2026-12-17)

- Rohan's grassland between Isengard (51), Helm's Deep (46) and Edoras (108), made from scratch by
  `tools/region/westfold_gen.py` (writes the westfold.*.json configs) and wired into the page by
  `tools/region/westfold_page.py`. Storage 0x1F04000, 258,020 bytes (banks.py: 2.52-2.76 MB, no walked-door overlap).
- Doors: Helm's Deep's east pass -> 118 entry 1, Edoras' west pass -> 118 entry 2 (they no longer lead to each other),
  Isengard's new Westfold road (south, east of the barricade) -> 118 entry 0; Isengard's door to Helm's Deep stays.
  The Westfold leads back west (46/4), east (108/3) and north (51/5). The Fords of Isen stay inside Helm's Deep.
- Level 118 has no blocks of its own: the ground is grown everywhere (region.py now allows zero blocks, and
  pack_objects.py a level without a block). The east pass's mountain gap had to be 700 px deep to open the way.
- Windows: build.py writes {step} paths with forward slashes so CFG JSON stays valid.
- Tests: walkcheck ALL OK (every place reaches every other); the neighbours' new arrivals reach their regions.
## The Westfold grown (v333, 2026-12-17, not live yet)

- `westfold_gen.py` scales the first draft's design by 1.8 x 1.5: the region is now 8576 x 3872 px (268 x 121
  cells), 523,168 bytes at 0x1F04000 (banks.py: 2.52-3.01 MB, no walked-door overlap), one tile zone (451 A + 147 B).
- Groves placed: 70 boulders, 231 trees and bushes, 69 stones, 628 tufts, all from the Rohan levels' own pieces.
- The north pass's mountain gap had to be opened 700 px deep, like the east one (the narrow neck filled with rock).
- The 3D World picture is now drawn with the trees and stones (`w3d_over.py`: the forest pkl over the mountains
  picture). Isengard's picture gets the Westfold road laid over the published one (`isengard_w3d_road.py`).
- `westfold_page.py --update [--r51]` refreshes the screen size, exits and 3D World entry after a rebuild.
- Tests: walkcheck ALL OK; region-banks PASS (run in a browser with a small require/vm shim, Node not installed).
- Art pass (same day): the main road 88 px wide with a 5 px wobble (76 px north road), so it never thins to nothing; the
  pieces go in clumps and strays (forest.py groves: "open" / "foot" / "clumps" scale each pass's chance by a density
  map): 64 boulders, 411 trees and bushes, 81 stones, 255 tufts, thickest at the mountains' feet. 527,448 bytes.

## The Wold and the Entwash vale (level slot 119, v334, 2026-12-18, not live yet)

- `tools/region/wold_gen.py` writes the wold.*.json configs; `wold_page.py` wires the page. 7776 x 4096 px,
  593,976 bytes at 0x1DB2000 (banks.py: 1.20-1.76 MB, clear of Fangorn 2.00-3.43 and Edoras 0-1.19), one tile zone.
- The Entwash comes out of the west edge below Fangorn's door and winds south to the south edge west of the Edoras door,
  so no road crosses it; its water is Edoras' (the mountains config's river_water; the page layer M119w.png is a copy of
  the live M108w.png, which tools/region/water.py made from Isengard's M51w.png, not in the recipe).
- Doors: west edge -> Fangorn entry 3 (its east eaves), south edge -> Edoras entry 4 (its Entwash pass). Fangorn's east
  door and Edoras' Entwash pass now lead to the Wold (entries 0 and 1); entry 2 is kept for the Eastfold, whose road
  already reaches the east edge.
- Fangorn's region file is the live v305 one with its door's two bytes changed (entry 4 level 108 -> entry 0 level 119):
  a rebuild with today's tools no longer matches v305 (961,756 bytes differ, 5.6 KB smaller). Edoras' rebuild matches
  live except its door bytes.
- Pieces: Fangorn's dark edge (Rohan trees, close, in the north-west), boulders, clumped trees, stones, reeds thick along
  the Entwash (forest.py's "water" density). Bush 48 is left out everywhere: its cut carries grey earth round its crown.
- Fixes (same day): the land outline now follows the Entwash's west bank, and mountains.py's new "rock_pockets" turns
  every walkable piece but the biggest into rock (the far-bank slivers, pockets at the map's edge), so no ground is out of
  reach; "no_lone_rock" took away a ring of rock standing alone near the south door. w3d_over.py shows the levels'
  see-through water colours on a bank tile beside the rock as the river (cyan specks in the picture only). 574,208 bytes.

## The Eastfold (slot 120, v335, 2026-12-18)

- tools/region/eastfold_gen.py writes eastfold.*.json (EF_WORK names the work folder; build twice after an outline change).
  Rohan's farmland under the White Mountains, 7776 x 3584 px, 546,248 bytes at 0x1ECB000 (2.29-2.81 MB, clear of Anorien,
  Edoras and the Wold). The Great West Road runs from Edoras' east road (west edge, entry 0) east past the Firien Wood
  (thick trees under the mountains, west of the stream) and fords the Mering Stream (two river reaches with a gap where the
  road crosses) to Anorien's west road end (east edge, entry 2); a track runs north from the road to the Wold's east road
  (north edge, entry 1). Haystacks (props 81, 82, 87) and copses round five farmsteads (forest.py's new "farms" density:
  soft discs at set places).
- Doors re-pointed: Edoras' east road (was Anorien entry 3) now into the Eastfold entry 0; Anorien's west road (was Edoras
  entry 5) now into the Eastfold entry 2; the Wold gains an east door (to the Eastfold entry 1) and an arrival (entry 2).
  Edoras' and Anorien's rebuilds differ from live only in those door bytes.
- Page: tools/region/eastfold_page.py (as wold_page.py); wold_page.py --update now knows the Eastfold's 3D World screen.
- Checks: walkcheck ALL OK (Eastfold, Wold); banks.py 0 walked-door overlaps; region-banks test PASS.

## Slot sharing: several regions in one level slot (v336, 2026-12-18)

- The empty level slots are used up (118 Westfold, 119 Wold, 120 Eastfold), so a slot can now hold several regions. The
  page (043-regionsjs.html) picks the region by where the game is heading: the next level (0x030041F8) and the hero's
  **arrival entry, IWRAM 0x03003F68 + player** (not 0x030041F4: that is the load's mode, 0 for a door, a fall or campfire
  travel, 5 for a save's load or the level select).
- The arrival entry is kept in saves: the save header packer writes it at 0x0803CBA0 (`ldrb [0x03003F68 + player]`, next
  to the level and 0x03003240), and the unpacker restores it at 0x0803C634 together with the level (0x03004174) before the
  load, when [0x03004144] & 0x20 is clear and [0x03003C00 + 0x358] <= 1 (otherwise it clears it to 0). So a save made in
  a shared-slot region loads back into it with no page-side record; the page's own memory of the last pick
  (localStorage "rotk-slot-pick") is only a fallback (the level select keeps a stale arrival).
- A fall reloads the level with arrival 0 and mode 0 (0x08033170(1, 0, level)); that keeps the region the hero fell in.
  Campfire travel writes the campfire's arrival (045 warp), so a campfire in another region of the same slot switches.
- Each sharing region's 043 line lists `entries` (its arrivals; no number in two regions of a slot) and `tab`: its slot's
  level-table record (0x08069A58 + 0x4C * slot) and object-table record (0x0806C0F0 + 12 * slot), from pack.py
  tables.bin. The page writes the picked region's records (and its data, and a zone table holding only its zones for that
  slot) into the cartridge before the load, in the engine and in the page's cartridge copies (a P2 joining). 007 keeps
  one region's records from the build; the page writes the picked one's anyway.
- Regions sharing a slot must never be joined by a door: banks.py checks that (and distinct entries). 3D World entries
  name a sharing region (`region: "<043 name>"`) and doors into one give the arrival as a 4th number `[x, y, at, entry]`.
- Build: PACK.json `"shared": true` (and `"file"`, the region file's name, e.g. "R118b"); pack.py adds `shared`,
  `own_entries` and `file` to region.json; tools/page/regions.py then writes `entries` and `tab` into the 043 line.
- tools/test/region-banks.js "shared": two regions in slot 120, doors in by arrival 1 and 3, a fall, campfire travel, two
  save loads and a joining P2's cartridge copy: PASS (run in a browser harness on this PC, no Node).
- Not covered yet: 028's banner/story-map data (SZ, EE, names) and 041's 3D World are keyed by level; a sharing region
  needs `window.__regionOf(level)` there (the first sharing region wires it).
- Anorien moved to 0x1F81000 (3.00-3.29 MB, v336), past the Pelennor's end (0x1F800D8): the story door Anorien <->
  Pelennor no longer swaps over the region the game is in. It still clears Edoras, the Eastfold and Mindolluin
  (banks.py: 0 walked-door overlaps; one story-door overlap left, Mindolluin <-> Pelennor Camps).

## Gondor's links: three wild areas planned, the Druadan Forest road built (v336, 2026-12-18, not live yet)

The game has no empty level slots left, so Gondor's new country shares the Rohan slots (043 'entries', above). Each new
area takes arrival entries 3 and 4 of a slot whose Rohan region keeps 0-2. tools/region/banks.py placed all three
(plan file: an extra region per area with its size estimate and neighbours; room left after each in brackets):

| area | lore | slot (shares with) | base | joins |
| --- | --- | --- | --- | --- |
| **Druadan Forest road** (built) | RK V 5: the Great West Road under Amon Din; the Rohirrim's camp in the forest; Ghan-buri-Ghan's Stonewain Valley | 118 (Westfold) | 0x1D71000 (0.94-1.54 MB) | Anorien (west), Mindolluin's north road (east) |
| Lebennin and the Erui crossings | RK V 9 / VI 4: Aragorn's ride from the Paths of the Dead over the Erui to Pelargir; the green fields and seven rivers | 119 (Wold) | 0x1D2C000 (0.67-1.34 MB) | the Pelennor (the Footpath), the Anduin, Pelargir |
| Southern foothills | the White Mountains' feet south of Minas Tirith; the road up from Lossarnach | 120 (Eastfold) | 0x1D41000 (0.75-1.37 MB) | the Pelennor (the Footpath), the White Mountains |

No sharer may have a door into its own slot's partner (banks.py check_shared); none of these does.

**The Druadan Forest road** (tools/region/druadan_gen.py, druadan_page.py; 7776 x 3488 px, 629,648 bytes): the Great
West Road enters from Anorien's beacon hills at the west edge (arrival entry 3), runs under Amon Din's spur (a notch
of rock from the north edge) and along the forest's north eaves, and goes down to the Pelennor at the east edge
(Mindolluin's north road, entry 4). The dense golden forest (Mindolluin's levels' own autumn trees, about 800, with
the Outpost's russet brakes between them) fills the land between the road and a long ridge; south of the ridge the
Stonewain Valley's road leaves the Great West Road at a fork and rejoins it near the east end, the hidden way round.
Ground: the levels' dry straw, rounded patches of brown earth, trodden roads. Walkcheck: every spot reaches every
other. The Footpath's standing stones were tried as watch-stones along the Stonewain road and dropped: cut from their
ground they show as thin grey lines.

Anorien's east road (was: to Mindolluin entry 3) and Mindolluin's north road (was: to Anorien entry 4) now lead into
the road (slot 118, entries 3 and 4); the road's ends lead on to them by those same entries.

**A shared slot on the maps.** The 3D World, the Story map's banner and the sky are keyed by level number. A sharing
region may name a 'screen' (the road: 218, which no level uses): window.__screenOf(lv) gives the picked region's
screen, and __lvName (028, the menus' place name) and the region banner (044) go through it. The 3D World has the
road as its own entry (at 218, region "Druadan"), and the Westfold's entry says region "Westfold". Mountain layers
of a shared slot carry 'region' too (tools/page/mountains.py --region NAME --file TAG): a layer draws only while its
region is picked (the road's is M118d). The sky (014) takes a region's 'sky' in place of its slot's: the road has
null, so it keeps its own palette's sky (Mindolluin's), not Rohan's. The light groups put 118 and 103 both in
"Plains", so nothing changes there.

## Lebennin and the Erui crossings (slot 119, shared with the Wold, v337, 2026-12-19, not live yet)

The second region that shares a level slot (tools/region/lebennin_gen.py, lebennin_page.py; 7776 x 4576 px). The road
south from the Pelennor (north edge, arrival entry 3) runs south-west through Lebennin's green fields, wades the Erui
at its Crossings and the Sirith further south, and comes down to the Anduin at the Corsair camps (south edge, entry 4).
Lore: RK V 9 and VI 4 (Aragorn's ride through Lebennin to Pelargir and the fight at the Crossings of Erui). It is grown
from the Anduin levels' own tiles (level 2's tile set and palette): their green grass with darker patches, cobbled
path, river water (the page's water layer is the Anduin's, M2w.png) and tall autumn trees with orange shrubs. Woods
stand on the White Mountains' feet in the west; two low hills of grey stone stand in the fields.

**Fords** (region.py rivers 'fords': [[x, y, r]], new): a river's water is left out within r px of the point, with an
edge as ragged as its banks, so the road crosses on dry ground and the banks curve round the crossing. Walkcheck: every
place reaches every other, and the rivers' water away from the fords is not walkable.

The Pelennor's south road (was: to the Anduin, entry 3) and the Anduin's north road (was: to the Pelennor, entry 6) now
lead into Lebennin (slot 119, entries 3 and 4); Lebennin's ends lead on to them by those same entries. Its screen is
219 ("Crossings of Erui", banner "Lebennin"); the Wold's 3D World entry and mountain layer say region "Wold". Sky: null
(level 2 has no sky entry of the page's, so the palette's own).

## The southern foothills (slot 120, shared with the Eastfold, v338, 2026-12-19, not live yet)

The third region that shares a level slot (tools/region/foothills_gen.py, foothills_page.py; 7776 x 3584 px). The
road from the Pelennor's west road by the Edge (east edge, arrival entry 3) climbs west through the olive meadows under
the White Mountains' southern face, wades three streams that run down from the snows, and reaches the White Mountains'
east road (west edge, entry 4). Lore: the vales of the mountains' southern feet towards Lossarnach (RK V 1). Snow lies
along the north under the peaks, with the levels' snow-laden trees and spires; the meadows have the levels' firs in
shelter woods round six farmstead spots, in stands and alone; two rocky knolls. Grown from the White Mountains levels'
own tiles (level 123's tile set and palette, sky 123), with their own rock and snow ledges for the mountains and the
Wold's water picture for the streams.

The levels have no earth or cobbled path: their grey stony ground only shows as specks in the grass, so the road is
trodden old snow (it is March in the story). A road tone that shares the snow tone's tiles needs 'dry_own' (region.py),
or drying the road's edges turns all the snow back into grass.

The Pelennor's west road (was: to the White Mountains, entry 3) and the White Mountains' east road (was: to the
Pelennor, entry 7) now lead into the foothills (slot 120, entries 3 and 4). The White Mountains file rebuilt on this PC
matches the live file but for those door bytes (24 bytes: 3 boxes x 4 copies); the Pelennor ships as the live file
with both door changes patched in (Lebennin's south road and this west road, 18 bytes each), keeping its live size
and records. Screen 220 ("Southern Foothills", banner "Lossarnach").

banks.py: a door between two shared slots (the Wold's into 120, the Eastfold's into 119) needs its arrival entry as a
4th element in its 041 entry, or banks.py cannot tell which sharer it joins (the page itself picks by the game's
arrival entry, so play was never affected).

**Foothills, second build (same day): the Anduin set.** A snow road through olive meadows read wrong for Lossarnach's
green, farmed vales. One region cannot join two tile sets (the lower vales on one set, the snowy heights on another):
pack.py draws every tile from 'tileset_level's set, and the level entry gives the level one palette, loaded once; two
sets would need their palettes merged into one and a per-zone tile source in pack.py, or the page swapping palettes at
a zone line, none of which exists. The Pelennor's own set is no better here: it is the battlefield's trampled earth and
straw. So the foothills are now grown from the Anduin levels' set, the greenest with a made road: green grass with
darker fields, the cobbled road, the levels' tall autumn trees close round six farmsteads (they read as orchards),
woods up towards the mountains, orange shrubs, four rocky knolls, the Anduin's water in the three streams, its hills
round the vales. The snow country is the White Mountains region itself, through the west door. 444,448 bytes, 0.75-1.18
MB; walkcheck ALL OK. The White Mountains try is kept in git history (5938917).

## Osgiliath and South Ithilien (slot 118, third sharer, v339, 2026-12-19, not live yet)

The walk the game skips between the Pelennor and the Ephel Duath (tools/region/osgiliath_gen.py, osgiliath_page.py;
7776 x 4480 px, 702,480 bytes, 0.76-1.43 MB). The Rammas' east road comes in from the Pelennor (west edge, arrival 5),
runs through the ruins of Osgiliath on both banks of the Anduin (the Black Road level's olive ground, its rubble heaps
close together), crosses the river where the great bridge stood (a ford, r = 300 px, wider than the river's half
width, or the dry spot is an island and turns to rock) and climbs east through Ithilien's woods (the North level's
own green grass, grey path, trees and flowering shrubs) to the Cross-roads, where it splits: the north road to North
Ithilien and the Black Road (east edge, entry 7), the east road up to the Morgul Vale (east edge, entry 8). The river
road south from the west ruins leads to the Pelennor camps (south edge, entry 6). The Anduin is the page's Anduin water
(M2w). Screen 221 ("Osgiliath", banner "Ithilien"); sky null (level 60's own palette).

- **Slot 118 now holds three regions**: the Westfold (entries 0-2), the Druadan road (3-4) and Osgiliath (5-8). The
  page's pick (043: the region whose `entries` hold the arrival) and banks.py's checks are generic; mock test PASS.
- **The Pelennor and its camps now meet through Osgiliath.** The camps' live file can't be rebuilt as it is live (a
  rebuild on this PC places 64 objects the live file keeps parked at (8, 8): 252 bytes differ), and its east side is
  all rock, so no new door could go in by bytes alone. Instead the Pelennor's east road (was: to the camps, entry 3)
  and the camps' west road (was: to the Pelennor, entry 4) are both re-pointed into Osgiliath (entries 5 and 6),
  patched in the live files (18 and 12 door records); Osgiliath's doors lead on by those same entries.
- **The Black Road and the Morgul Vale rebuild byte for byte as live**, so they ship rebuilt with their new west doors:
  the North (60) opens on its west side (OPEN 'w' and a mountain `open` box along the way, or the rock band covers
  it), a path to the edge, three boxes to Osgiliath (entry 7), arrival 3; the Vale of Morgul's existing way west gets
  three boxes to Osgiliath (entry 8) and arrival 4. Walkcheck ALL OK for both (the Morgul arrival reaches the Vale's
  entry). The gens read their work folder from RG_WORK.
- Forest: a grove pass's `area` must be clamped to the region (a negative y made the slice empty: no trees at all).
- **The broken bridge** (coordinator's lore note: the Anduin at Osgiliath is too wide to ford): the crossing is now a
  narrow causeway of fallen stone along the road, a chain of small dry spots (`fords` r = 88 every 55 px over 840 px)
  instead of one round ford, the road's grey path across it, the bank lip stones along its sides and the rubble heaps
  piled at both its ends. Walkcheck ALL OK. 700,888 bytes.

## Mordor's links: the Morgai and the plain of Gorgoroth (slots 119 and 120, third sharers, v340, 2026-12-19, not live yet)

Two walks the game leaves to story doors (tools/region/mordor_gen.py morgai|gplain, mordor_page.py):

- **The Morgai** (RK VI 2; slot 119, entries 5-6, file R119m, 7776 x 2816 px, 253,476 bytes, 0.86-1.11 MB): the trough
  between the Ephel Duath and the Morgai's inner ridge, the Gorgoroth levels' own ash, rocks, pits and a rare crystal,
  rock outcrops. West end: Cirith Ungol's Campsite, which now opens on its east side (a way out to the region's edge,
  door to the Morgai, arrival 4). East end: Gorgoroth's Orc Road west door (was: back to the Cirith Campsite) now leads
  into the Morgai; Gorgoroth arrival 4 at the Orc Road's west end.
- **The plain of Gorgoroth** (RK VI 3; slot 120, entries 5-6, file R120g, 7584 x 3168 px, 248,332 bytes, 0.27-0.51 MB):
  the open ash from the Gorgoroth Campsite to the Mountain, the Mount Doom levels' own ash, pits, cones and slag. North
  end: the Gorgoroth Campsite now opens on its south side (door to the plain, arrival 5). East end: Mount Doom's Foot
  west door (was: back to the Gorgoroth Campsite) now leads onto the plain; Mount Doom arrival 4 by it.
- The story doors stay as in the game (the Cirith Campsite's Orc Road door, 7 -> 42, and the Gorgoroth Campsite's door
  to the Foot, 40 -> 27): the chapters still move on by them; the walked ways are a second route beside them.
- Cirith Ungol, Gorgoroth and Mount Doom rebuild byte for byte as live, so they ship rebuilt with these doors. Cirith
  Ungol grew to 901,936 bytes (0-0.86 MB): the Morgai's base moved to 0x1D5D000 to clear it. banks.py: 0 walked-door
  overlaps. Walkcheck ALL OK for all five; every door box stands on walkable ground (a check over all the new regions'
  doors, by the forest step's walk data). Mock test PASS.
- Slots 119 and 120 now hold three regions each (Rohan 0-2, Gondor 3-4, Mordor 5-6).
- Art pass (the coordinator's review: "fix the bareness"). Both regions are now on the Gorgoroth tile set (levels
  40-43: the plain was first on Mount Doom's, whose scan has no standards, fire rings or bone pits).
  - A trodden track of the levels' own darker ash (a 'paths' tone, lum 55-95) marks each way. A redrawn path's
    'wobble' must stay well under half its width: the 8 px redraw drops every spot where noise x wobble > w/2, so
    wobble 28 on a 56 px track broke it into pieces (now w 64, wobble 9).
  - Morgai: a dry stream bed (a lighter 'bed' tone 200 px wide, lum 96-118) with a thin trickle of water down it,
    south of the track (it never crosses the way); ragged outcrops (16-point blobs, not boxes); low dark scrub
    (ids 116-118, 40, 90, 91) in 16 clumps with open stretches between; boulders thickest at the cliff foot; a few
    great crags; a few orc standards near the Orc Road end.
  - Plain: three orc camps by the way (standards and a fire ring), pits and bone burrows round them, fire vents
    (the cones with lava, 132/133/153/158/174) in clumps towards the Mountain (east), slag heaps in clumps.
  - Pass order matters: one zone's tile room is shared by every pass, so the big rare pieces (standards, crags)
    go first; put after the scrub, they found no tile room and placed none.
  - These pictures use w3d_over.py (ground plus the placed pieces), as the Westfold's do. Gorgoroth's and Mount
    Doom's own pictures still use w3d_preview.py (ground only), which is why they looked bare on the map.

## The town camp at the Firienfeld (Dunharrow, v341, 2026-12-20, not live yet)

The plan's "town camp at Dunharrow", first (camp) stage, in the Dunharrow region round the game's own Camps level (30,
the Firienfeld muster): tools/region/firienfeld_gen.py writes the build's new props and forest steps, the forest
config, the waypoint's arrival and walk points; the layout is tools/region/firienfeld.ids.json.

- Dunharrow rebuilt here (from the lore-palette ROM copy, kept beside the ROM) byte for byte as live, so it ships
  rebuilt. File 654,316 bytes (was 652,376), 2.00-2.62 MB; banks.py 0 walked-door overlaps.
- Pieces: the Camps level's own scan (LEVELS=30): white tents 9 and 18, stone fire rings 5 and 15, pine 29. The
  level's banners, carts and crates are objects (sprites), not tiles: none are in the scan, so the camp has no wagon or
  chest pieces yet. Its broad tree (7) scans broken (roots and scraps only): not used. Every piece is already loaded in
  the Camps level's zone, so the camp costs no tile room.
- Layout (region px): the gate where the track from the Stair enters the meadow (a pine each side, two guard fires);
  the waypoint fire on the muster ground north of the old camp (3668, 3568), kept open round it; a market street of
  four empty tents flanking the east track; the smithy's and the healer's tents with a fire each south of it; the
  commander's tent (where the stash will be) and a supply tent with a fire on the west meadow beside the west track.
  Pieces were checked off the track tone and on walkable ground before placing.
- Waypoint: region arrival entry 4 by the fire (facing south); page 045 CAMPS "firienfeld" (levels 32 and 31, entry 4).
  A CAMPS row may now carry a name and a place line (c[6], c[7]) so two fires in one region list apart ("Firienfeld /
  Town camp" beside "Dunharrow" at the Dimholt).
- The picture now uses w3d_over.py, so the placed pieces show on the 3D World map.
- Walkcheck ALL OK (the gate, the waypoint, the market, smithy and healer, the commander's tent reach every old point).
- v341 went live 2026-12-21 (Jordan's go).

### Camp objects: barrels (v342, 2026-12-21, not live yet)
- Headless look at level 30 (Playwright on this PC; the page's classic view with the mGBA core, fed the local ROM;
  the wide engine's 13.8 MB wasm halves can't be fetched from the artifact, so the region itself can't be seen
  headless; the classic view shows the plain levels only; script C:/Users/jorda/lotrmod-work/pw/look30.js):
  - type 0x15 = barrels (kinds 0-2). Its (group, script) at +10 is 0 0 in all 468 of the game's: they run nothing.
  - type 0x05 by the camp's fire rings shows a flame. Its +13 is a (group, script) link in most of the game's 0x05
    records, so I left them out.
  - type 0x14 (118, 725) showed nothing on screen.
  - The camp has no banner, cart or crate objects. The standard-bearer figures are tiles (already in the camp).
- pack.py 'barrels': [[x, y, kind, note], ...] places the game's barrel record on the nearest open spot, into the base's
  group 0, as the 'finds' are. Firienfeld: 10 barrels (stash by the commander's tent, supplies, the market stalls,
  the smithy's and the healer's). Group-0 additions 22 -> 32 records, runtime bytes 3738 -> 3958.
- Dunharrow 655,084 bytes; walkcheck ALL OK; banks.py 0 walked-door overlaps; mock PASS.
- To check in play: the barrels stand and can be broken as in the levels (the game's own behaviour), and the camp's
  object count stays smooth.
- v342 went live 2026-12-22 (Jordan's go): 1797975280-802e.

### Character select roster, tested (v343, 2026-12-22, not live yet)
- Headless test on this PC (C:/Users/jorda/lotrmod-work/pw/roster.js): the classic view, with a mock account db that
  serves a local copy of Jordan's save (nothing is written), and a stand-in for the wide engine's handle so the HD menus
  run over the classic core. Jordan's 8 heroes, from the game itself: page 1 Aragorn 9, Legolas 5, Eowyn 5, Frodo 8;
  page 2 Aragorn 9, Gandalf 51, Sam 1, Smeagol 1.
- The 8 cards show the right hero, level and place. A tap on a page-1 card (Legolas, Eowyn) and on a page-2 card
  (Aragorn, Gandalf) loads that hero into their level.
- Fixed: an empty card did nothing (Load Game's A does nothing on an empty slot). It now backs out to the title and
  takes New Game (Select Hero, state 8): tested with a copy of the save with slot 4 cleared. "+ New hero" no longer
  runs off the card.
- Smeagol (page 2, slot 4) doesn't load from the game's own Load screen either: his slot has no gear and level
  screen 0. That's the save's data; it was the same before the roster.
- Gear: a slot header's first 8 words are the worn gear in hero order (body, weapon, off hand, helmet, cape, gloves,
  footwear, amulet). Checked in the game: after a load, 0x03003C3C (hero + 0x3C) holds the slot's 8 words as they
  are. Each card now shows its weapon (word 2) by name (window.__itemNameOf), in its tier colour darkened for the
  card's paper.
- v343 went live 2026-12-22 (Jordan's go): 1797979753-66c2.

### Smeagol's slot (v344, 2026-12-22, not live yet)
- Backups of the save docs before any change: C:/Users/jorda/lotrmod-work/save-backups/*.20261222T2250Z.json (and .bin).
- Jordan's Smeagol (page 2, slot 4) is a Bonus Maps hero, and his slot is valid (checksum 0, hero 7). Smeagol can't be
  picked in New Game (its ring is the 6 story heroes); the slot screen's Select Hero for Bonus Maps makes him.
  Tested on a copy, headless:
  - Bonus Maps -> his slot -> Choose Your Path -> Moria plays him (Hall Top, 82, a fresh Cloth Shirt in his pack).
  - Saving from a bonus map writes level screen 0 again (the game keeps no story place for a bonus run).
  - Load Game won't start him: not with his own slot, and not with a story screen (6) written into a copy either.
    The game has no story path for hero 7.
  - Correction (same day, v345): Sam (6) doesn't load from the game's own Load screen either (it writes level 6 and
    stays on the slot screen); I had wrongly read his load as working. Both are Bonus Maps heroes.
- So no save data changed. The fix is in the roster instead: Sam's and Smeagol's cards read "Bonus Maps", and a tap
  backs out to the title, opens Bonus Maps on that page and slot, and lands on Choose Your Path. Tested headless with
  Jordan's save (cards 7 and 8 -> state 24 with page 2 shown).

### The hub (front end piece 2, design, 2026-12-22)
Like Diablo 2's main menu, the setup screen offers three ways in, instead of the single Play button:
- **Play offline**: the Play button's own start (solo, your saves). It is also the default.
- **Host a game**: opens a level pick on the same screen ("Story, pick on the path screen" plus the mission list
  the in-game Multiplayer menu uses: LEVELS in 011). The pick hosts right there through `__onlineStart({host, level})`.
  No reload is needed, since the game hasn't started yet. While waiting, the existing status line and Cancel show.
- **Join a game**: the open games, live from the Play Room's shared room (`lobby.peers()`, the same `presence.host`
  that the in-game list reads). Each row shows the host's name, what they picked ("Story" or the level name),
  and how long they've been waiting, plus a Join button: `__onlineStart({join: room})`. With no games:
  "No open games right now". The list updates on `onPeers` and every 20 s, so the waiting times stay current.
- The host's lobby presence gains `level` (old pages ignore it; rows from old hosts read "Story").
- Without the shared room (not signed in, no room API), Host and Join stay disabled with a note. Until the game
  file is ready, all three wait, as the Play button does.
- An online pick made from the in-game Multiplayer menu (the reload path with sessionStorage "rotk-online") keeps
  the old single button, which already says what it will do. Cancel goes back to the hub.
- `#play` stays in the page (hidden behind the hub); `window.__hubOff = 1` shows the old screen.
- Look: the Play Room's stone, ember and gold. Three tall slabs with the Cinzel display font, each with a line
  underneath saying what it does; the open-games list sits in a parchment-dark panel under Join.
- Built (v345, in 010): tested headless (C:/Users/jorda/lotrmod-work/pw/hubtest.js) with a mock account whose room
  serves 2 open games, plus one of this tab and one with a bad room name (both left out), and records every call:
  - Signed out: Play offline works; Host and Join are disabled with the note.
  - Join: the list shows "Ana's game, Minas Tirith, waiting 3 minutes" and "Bo's game, Story, waiting just now".
    Join calls lobby.join("rotk-abc12345") and shows "Joining…". Cancel leaves the room, clears the host flag and
    shows the hub again. With no hosts, the list shows the empty line.
  - Host: 26 level buttons. Minas Tirith hosts: the game room's presence (role, cfg, crc, sav, level), then the
    lobby presence {host: {room, at, level: 69}}, then "Waiting for a friend to join".
  - Play offline starts the game (the classic view in the test).
  - Not tested here: two real players linking up (that part is the existing online code, unchanged).

### Load into town (front end piece 3, design, 2026-12-22)
Every hero who loads a saved game wakes at the Firienfeld town camp (the waypoint fire, Dunharrow region 32,
arrival entry 4). The story goes on from there through the campfires.
- **How the game loads:** (measured headless) A on a slot in Load Game loads the hero data, then asks for the level
  change: 0x030041F0 = 0x81 (pending), 0x030041F4 = 5 (a save's load), 0x030041F8 = the slot's level (byte 0x68),
  arrival 0x03003F68 = 0, LASTSLOT 0x03005834 = the slot. This lasts about 0.3 s in state 9 before state 1. The page
  catches that pending change and sends it to level 32 with arrival 4 and mode 0 (the door and campfire mode). Tested:
  the hero (gear, slot) arrives intact.
- **The story rule:** a hero's story position is the level they are in (the save keeps just that level, byte 0x68;
  each level's doors lead on). Camp mustn't lose it:
  - The page keeps each saved hero's **journey** level (story[hero], with the lit campfires: this device plus the
    account doc `campfires`, field `story`). It is set from the level a load was heading to, and after that from
    every level the hero plays in, except the camp's own region (32, and 31, which loads it). A save made in camp
    writes 32 into the slot as the game always does, but the journey level stays as it was.
  - At the camp fire, the Travel list opens with **"Your journey: <region> · <place>"**. It takes the hero to that
    level's start, the same way campfire travel does (the seam's black screen with the place name). Lit campfires
    follow under it, as before. Story progress itself doesn't change; the hero walks on from where they were.
  - Heroes whose journey is in Dunharrow (Aragorn's, Eowyn's chapters there) wake in camp, which is in their own region.
  - If no journey level is known (another device without the account doc, and a slot saved in camp), only the lit
    campfires are offered.
- **New heroes:** New Game is not a load, so a new hero's opening plays as the game has it. Camp starts from their
  first load after that.
- **Bonus Maps heroes (Sam, Smeagol):** their cards go to Bonus Maps (v345), which is not a Load Game load, so this
  leaves them alone. Bonus Maps' own runs (mode 4 slot screen) aren't touched either.
- **2 players:** P2 on one page: the game places the hero being played at the camp fire, and the campfire module's
  "put P2 beside you" places P2 (as campfire travel does). Online: the change is written into both games on the same
  frame (as campfire travel and the wake-at-campfire do), so both heroes land at the fire. Online games started on
  a picked level (Host -> a mission) are a warp in play, not a load, and go to that level as picked.
- **Saving:** save on exit and the pause menu save the slot the hero was loaded from (unchanged). In camp the slot
  records level 32. The next load wakes in camp anyway, and the journey level is the page's.
- **Character select:** the roster's place line shows the journey level when the page knows it.
- `window.__townOff = 1` turns it off (loads go to the saved level as before).
- Built (v346, in 045 with the campfires; the roster's place line in 039). Tested headless (roster.js with a stand-in
  for the 2-player handle, so the campfire module runs over the classic core):
  - Eowyn (page 1, slot 3, level 113): the load goes to level 32 with arrival 4 and mode 0 and plays. Her journey
    is p0s2 = 113. Gear is intact (checked before for the same change).
  - Gandalf (page 2, slot 2, level 17): he wakes at the camp, and his journey is p1s1 = 17. Fixed: the key comes from
    the slot screen's page (the session page is set only after the load). A level change to 51 then moves his
    journey to 51.
  - Smeagol through Bonus Maps -> Moria (82): no camp, and no journey written.
  - Not tested here (needs the Wide engine and regions): the arrival spot at the waypoint fire in the region, the
    Travel list's "Your journey" entry, P2 placed beside, online.

### The journey can't be overwritten (v347, 2026-12-22)
- v346 went live 2026-12-22 (Jordan's go): 1797982974-077a.
- Fixed:
  - **The account copy could be wiped.** A device that wrote its campfire memory before reading the account copy (a
    fresh device lighting the camp fire) skipped the account's journeys because its own copy looked newer, and then
    wrote its empty journeys back. Journeys are now [level, time] per hero and merge per hero by time. The page writes
    the account copy back only when it has newer journeys.
  - **P2's journey:** P2 plays in P1's level, and P2's slot is saved with P1's level. P2's saved hero now gets the same
    journey (set at the load and followed after it, as for P1).
  - **The camp region** is 30, 31, 32 and 34 (Dunharrow's merged Camps, Campsite, Hills and Plateau; 31 is also the
    alias slot). v346 left out 30 and 34.
- tools/test/camp-journey.js (headless, a copy of Jordan's save, a mock account that keeps what the page writes):
  17 checks, all pass:
  - Eowyn loads into camp with journey 113.
  - Save on exit in camp runs (ASRES 1, the slot records 32) and the journey stays 113.
  - The pause menu's Save Game in camp writes the slot (32) and the journey stays 113. The account copy holds 113.
  - Reload on the same device: camp, journey 113.
  - Another device (no localStorage, account copy only), with the account's answer held back until after the page
    has written its own campfire memory: 0 before the read, 113 after it, and the account still holds 113.
  - In play, levels 30, 31, 34 and 32 leave the journey alone (51 before, 51 after), while a story level (51) does
    become the journey. The classic view has no regions, and warping into 31/34 stops its core, so these are checked
    through the level bytes the page reads.
  - Not covered headless: P2 itself (needs the link engine). The P2 path is the same code with P2's slot key.

### Door graph between regions (2026-12-22, Phase 2 Step 4, part 1)
- tools/test/door-graph.py checks every door in tools/region/*.pack.json, statically. For each door it checks:
  - the door's (level, entry) picks a region; shared slots 118/119/120 pick theirs by the arrival entries, as the
    page's 'entries' do;
  - that region has an arrival for the entry;
  - the way back exists.
- Result: 57 passes, all lead to a region with a matching arrival, 0 fails. These are one way, all by design:
  - Dunharrow's north pass goes to Edoras entry 0, Edoras' own start.
  - Pelargir goes to the Anduin entry 0.
  - The Cirith Ungol pass goes to the Morgul Vale entry 3; the Morgul Vale has no door back to Cirith.
- pack.py asserts, when it builds a region, that both players' arrival spots are walkable. The running game
  (region swap, arrival, slot sharer pick, picture) still needs the Wide engine. Its files (wide/rotk-link-0/1/2.wasm,
  13.9 MB each) can't come out of the artifact here: read_file serves up to 4 MB. Building it needs emsdk and
  gbarecomp (github.com/mstan/gbarecomp), neither on this PC.

## Phase 4, item 1: Orthanc's floors inside the tower (design and survey, 2026-12-22, nothing built)

Asked: Orthanc's interior floors stacked inside the tower, made from Tower Door, Tower Levels and Orthanc (the top);
how the outside shows the floors; a Saruman fight for every hero, from game art if level 53 has none.
Survey: tools/story/parts.py (per level: the part each story variant gets, every record group, every script), level
sizes and tile sets from tools/join/cells.py, and headless runs with Jordan's save copy (classic view).

### What the game has
| level | size px | tile set | parts (variant -> part) | doors and story records |
|---|---|---|---|---|
| 55 Tower Base | 800 x 640 | outdoor (0x8939…) | Aragorn 1; Frodo, Eowyn, Gimli, Sam, Smeagol 2; Gandalf 3; Legolas 4 | part 1: door -> 57 Tower Levels; part 2: door -> 54 Orthanc Tunnel; parts 3 and 4: script op 19 -> 50 Campsite. A record 0x26 in every part (372,98, or 482,13 for Gandalf and Legolas: the parley at the tower top) |
| 54 Orthanc Tunnel | 736 x 832 | underground (0x894F…) | all 1 | door -> 52 |
| 52 Uruk Hatchery | 896 x 1824 | underground | all 1 | door -> 56 |
| 56 Tower Door | 448 x 448 | underground | all 1 | door -> 57 entry 3 |
| 57 Tower Levels | 2240 x 480 | tower (0x895B…) | Aragorn 2; Gimli, Sam 3; the rest 1 | part 2 only: 3 stair records 0x0F (53,306 -> 593,289; 947,302 -> 1488,295; 1154,295 -> 1755,294), door -> 53 at 2101,306, spirit shrine. Part 3: door and op 19 -> 50 Campsite. Part 1: op 28 (story slides) -> 55 |
| 53 Orthanc | 1248 x 768 | tower | variants 0-5 (all six story heroes) 1; Sam, Smeagol 2 | 14 records 0x2D (the purple stones on the floor), the Saruman record 0x26 (620,270), trigger zones (0x05), an Artifact (kind 2 at 493,169), forge. Part 1: exit door -> 50 Campsite, script 2 = op 28 (Aragorn's end-of-chapter slides). Part 2 has no exit door and ends with op 19 -> 50 |

- **The original paths.** The variant is set at a chapter's start; in Isengard it is the hero's number. They are
  Gandalf 3, Legolas 1, Aragorn 2, Gimli 5:
  - Aragorn: Tower Base -> Tower Levels (stairs) -> Orthanc (the fight).
  - Gimli: tunnel -> hatchery -> Tower Door -> Tower Levels part 3 -> Campsite.
  - Gandalf and Legolas: Tower Base (Saruman speaks from the top) -> Campsite.
  - So in the game only Aragorn fights Saruman. (The Story map module's chapter lists show 57 > 53 for Gandalf as
    well; the ROM's parts say otherwise.)
- **Level 53 already holds the fight for every hero.** Part 1 serves variants 0-5 and part 2 serves 6/7, with the same
  Saruman record, stones and trigger scripts. No new boss art is needed.
- **Headless check:** I loaded four heroes from the save copy and changed level to 53. Aragorn (variant 0), Legolas,
  Éowyn (4) and Frodo (6) all wake in Orthanc's lower hall and fight its orcs. Moved to the hall with the stones (560,300), the
  stairs and stones show. Not yet seen: Saruman himself. Standing at 300,560 started nothing in 20 s, so his entry
  needs the trigger traced (zones 05 at 294,542 -> group 3 script 4, and 372,599 -> script 5).

### Design
1. **One interior region in slot 57 (Tower Levels), with 53 merged and walked.** Both use the tower tile set; a region
   can't mix sets, so Tower Door (underground) stays its own level. Tower Levels' strip is four floor rooms joined by
   the three stair records. The region cuts the strip at the stairs and **stacks the rooms bottom to top**: floor 1 is
   the Tower Door arrival room, then floors 2-4, then Orthanc's hall on top. That is about 1248 px wide and
   4 x 480 + 768 = 2688 px tall. Each 0x0F stair keeps its jump; its target xy moves with its block, as
   level_scripts already does for 0x0F's xy.
2. **Every hero gets the way up** (`borrow_doors`, as v302 did for the tower door). This covers Aragorn's stairs,
   the door to 53 and the shrine. The story rule stays: Gimli's part-3 exit to the Campsite and the part-1 slides keep
   their own triggers, so each line ends where it did.
3. **Doors:**
   - Isengard's Orthanc door (5745,10450, -> 57 now) arrives on floor 1, and so does Tower Door's door.
   - The top's exit (53 -> 50 Campsite) becomes the way back down and out to the Isengard region at the tower's foot,
     not the Campsite (the Campsite is walked in the Isengard region now).
   - Alias slot 53 opens the region at the top, for saves made there.
4. **Saruman for every hero.** 53's part 1 already runs the fight for variants 0-5. Two changes:
   - Part 2 (Sam, Sméagol in Bonus Maps) gets part 1's exit.
   - Its op 28, Aragorn's end-of-chapter slides and level change, runs only for a hero whose chapter is Isengard and
     not yet done. For anyone else it becomes a plain return to the tower's foot, so beating Saruman can't run
     Aragorn's slides or change another hero's story. The Artifact keeps its own save bit, so it is picked up once.
5. **The outside shows the floors.** The Orthanc landmark layer (recomp/page/src/026, 656 x 576 px at 5408,9696)
   gets five window bands at the floors' heights, bottom to top.
   - A band glows while the party is on that floor: the page reads the hero's y in the interior region, so both
     players' floors can glow in 2P.
   - A band stays lit once that floor is cleared (kept with the save, like the campfires).
   - The top band shows a flicker while Saruman is alive, and goes dark once he's beaten.
   - Seen from the Isengard region, the tower shows how far up the party has been.
6. **Checks when built:**
   - door-walk.js: Orthanc door -> floor 1, stairs up and down, top -> foot, 1P/2P and online.
   - Saruman fight to the end for each story hero.
   - Aragorn's chapter still ends with his slides; Gimli's still exits to the Campsite.
   - Tile budget: two tower levels of one set fit one region's 1,019 tiles; still to measure.
- Open: trace Saruman's trigger (above) before building, and check that the stones (0x2D) and the 0x26 record work
  outside their own level's block.

### Orthanc build, part 1: Saruman traced (2026-12-23, classic view, Jordan's save copy)
tools/test/orthanc-look.js loads heroes from the save copy and changes level. Options:
- LV, HOLD: the level and how long to wait in it.
- TO=x,y: move the hero there.
- FIGHT=n: stay next to Saruman and swing.
- STONES: break the 14 stones from every side.
- SARHP=v: write Saruman's HP.
- SAVEDIFF: save after the fight and write the file.
- It also logs every record with its live object (kind, position).

Hero memory: current HP is at 0x03003D7C (0x3C00 + 0x17C, as the page's HUD reads it); max HP is at 0x03003CD0.

Saruman:
- **Trigger:** the trigger zone at 372,599 (record 0x05, 1 x 68 px; byte 13 = group 5, script 6) spawns group 5.
  Group 5 is the record 0x26, an object of kind 62: Saruman, 100 HP, 450 XP. His HP is the object's +0x5A.
- **Who gets him:** he appears in both parts: Éowyn (variant 4, part 1) and Frodo (variant 6, part 2). His art is
  the game's own, a white robe.
- **Not yet found: how he is beaten in play.**
  - Swinging next to him for 100 rounds, with Éowyn (level 5) and with Aragorn (level 9) at full HP, leaves him at
    100 HP.
  - The 14 stones (0x2D, kind 74, 1 HP) break to sword hits from the right side. Breaking all 14 changes nothing on
    his HP. Setting the stones' HP field to 0 doesn't break them (a hit does).
  - His object shows no field that changes from intact stones to broken ones, apart from position and animation.
  - Next step: read the code. That needs a disassembler (capstone, a pip download), so it waits for the owner's OK.
- **His defeat (SARHP=0) runs the game's own ending, whatever the hero:**
  - variant -> 3;
  - level change to 55 Tower Base (mode 4), where part 3 (Gandalf's parley) ends with op 19 -> 50 Campsite.
  - For Éowyn, the save then differs from the copy in her slot only. Bytes:
    - 0x67 variant 4 -> 3;
    - 0x68 level 113 -> 50;
    - 0x6C 1 -> 0;
    - 0x40-41 +450 (his experience);
    - 0x4C (HP);
    - 0x52 +1;
    - the checksum.
  - The file header (story progress) and every other slot are unchanged.
  - So the story fields at risk are the variant and the level (and the arrival). The guard (only variant 2 gets the
    ending) covers both. The experience and the +1 counter are a normal kill's.
- Approved for the build: the guard, and Orthanc's hall at the region's origin (0,0) with Tower Levels' floors
  stacked below it, so Saruman's absolute roaming spots stay valid.
- **The damage path, read with tools/thumb/thumb.py** (a Thumb-1 decoder written here; `--calls` lists BL callers):
  - **0x08011330(obj, dmg)** is the enemy damage routine. It returns without damage when:
    - 0x08011B20 says dodge: obj+0x69 bit 0x08, then a 15% roll;
    - obj+0xE8 bit 0x40 is set.
    Otherwise it takes away the row's +0x0C (defence; Saruman's is 2) with a minimum of 1, and subtracts the result
    from obj+0x5A. At 0 or below it sets +0x62 = 6 (dying) and +0x64 |= 2.
  - Its callers check the same rules first:
    - 0x08011908(attacker, target): target+0xE8 & 0x40 means immune; then the hit roll 0x08011AC0, a chance of
      accuracy + 50 - evasion, clamped to 10-95%.
    - 0x08011988(attacker, target, ...): the same checks.
  - Melee and projectile callers (0x080151D6, 0x08015870, 0x080163D0 …) also need the target's +0xE8 & 0x10040400.
    Saruman's +0xE8 reads 0xD800D29D: bit 0x40 clear, bit 0x10000000 set. By these rules he is hittable while I
    watched, and the 10% minimum hit chance should have landed in 100 rounds.
  - So my hits never reached 0x08011908 for him. Two possible causes:
    - something in the swing's own collision skips him;
    - he is only "solid" in some phase that my position writes (moving the hero next to him every round) never
      reach.
  - Next step, by the same method: read 0x08014E08 / 0x08010094 (the swing's target search before 0x080151B8), and
    log his +0xE8, +0x62 and +0x69 every frame while a hero walks up to him normally instead of being moved.

### Orthanc build, part 2: the interior region (2026-12-23, up to the engine wall; not on the page)
- Layout (b), chosen by the coordinator: Orthanc's hall (53) at the region's origin, Tower Levels (57) as one strip at
  (0, 768), in slot 57 (tools/region/orthanc_in_gen.py, orthanc_in.pack.json). The outside right of the hall is the
  hall's own plain stone redrawn tile by tile (gravel8), taken only from its pure edges (a wider pick put bits of wall
  in). Packed: 867 layer A / 468 B tiles in one zone, base 0x1E80000 (Isengard is in the first half).
  Later option (a): stack the four rooms vertically for the 3D World view; needs per-room offsets in pack.py.
- Checked in the classic view: Aragorn's line reaches the hall with story variant 2 (warped into 57 with variant 2,
  through the door at 2101,306: the hall loads with variant 2, so its part 1).
- Op 52's operands, decoded from its handler: [5] is the comparison (0 <, 1 <=, 2 ==, 3 >=, 4 >), [6] the value
  (docs/level-scripts.md had them the other way round).
- Defeat guard (pack_objects 'script_patches'): the hall's runtime script 13 (variant 3, then script 3: the slides and
  Tower Base's north entry) becomes `op 52: variant == 2 ? the original two : op 19 to level 55 entry 1`. Part 2
  (variants 6, 7: Sam and Smeagol's part) already goes down to the Campsite (op 19, 50 entry 1), unchanged.
- Every hero gets Tower Levels' three stairs and the door up (pack_objects 'borrow_base', their marker scripts cleared).
  Alias slot 53 opens the region at the hall's entry 0 (237, 264). Stone records (0x2D) carry no references.
- Window bands (tools/region/orthanc_windows.py): per floor, that floor's own south-wall windows, cut unscaled and
  unmirrored, one per horn at five heights (room 1 at the bottom, the hall at the top), each window used once; checked
  side by side with the walls at 2x. windows.json keeps each floor's region rectangle for the page. The page part
  (glow while the party is on a floor, lit once cleared) needs the wide view, so it waits for the engine.
- Saruman still takes no damage in the classic view, even walked up to normally (about 300 swings logged with his
  +0xE8 / +0x62 / +0x69: never the 0x40 immune bit). Next: the swing's target search (0x08014E08, 0x08010094).
- The swing's contact check 0x08014E08(a, b) read further: it skips b when b+0xE8 & 0x800, or b+0xF0 == 0x14, then takes
  the hit path (0x08014F38) when a+0xF0 == 0 and b+0xE8 & 0x10040400. Logged: the hero's +0xF0 is 0, Saruman's +0xF0 is
  0x26 and his +0xE8 0xD800D21D (0x800 clear, 0x10000000 set), so every check passes. The check is therefore never
  called for the pair: the next place is its caller's object pairing (who gets tested against the sword's box).

### Wide engine on Windows, door walks, the Westfold's width (2026-12-23, Stromme)
- The wide engine rebuilds on Windows (README "Windows build box", recomp/link/one/regen-win.sh). With CONFIG = the
  live game-link.txt the link config is byte-identical to live; the .wasm is ~55 KB smaller and rotk-link.js differs only
  in emscripten's main-loop code (newer emsdk). Region rebuilds on this PC: Paths, Moria, Harlond, Pelargir and Amon Sul
  come out byte-identical to the live files; Dimholt and Minas Tirith differ.
- tools/test/door-walk.js walks every door between regions in the real page (door-plan.py picks each start). The test
  runs the game's frames itself (the engine's tick with a virtual clock), so a slow headless browser walks as far as a
  real one. It falls back to a side-step round rocks, then to a start inside the box, which counts as a FAIL. CHAIN=1
  starts each door from the last door's arrival. 1 player on v347: all 57 doors land at the exact arrival spot; 55 are
  walked (Black Gate and Morgul Vale to Osgiliath need a side-step round rocks).
- **The game keeps a level's width in 32 px cells in one byte, 0x03005878** (Isengard 0xE7 = 231 cells; the height is
  16-bit at 0x03005864). The v333 Westfold was 268 cells (8576 px), which read as 12. It drew no ground (plain backdrop
  with the page's rock layer), and its west arrival froze the hero. That was live since v333, never seen in the wide view.
  Limit: **255 cells, 8160 px**; pack.py now refuses a wider region.
- Westfold v348: KX 1.8 -> 1.7 (253 cells, 8096 px), the doors and arrivals follow from westfold_gen.py. Its west pass
  was also walled in: the mountains' opening there was 200 px deep (the other two 700), so the arrival stood in a pocket.
  walkcheck.py printed "reaches nothing else" yet "ALL OK"; it now fails a place cut off from all the others. The six
  Westfold doors, in and out, walk in the wide view.
- **Saruman's defeat in the Orthanc region (found and fixed before going live).** His record (0x26, in 53 and 55) names
  the script his defeat runs at bytes 9-10 (group, script), as the Witch King's 0x28 does: 53 part 1 runs 14, part 2
  runs 2, and 55's are 0 0. level_scripts.py counted 0x26 as having no references, so the merged hall kept the raw 14
  and ran the region's own script 14: his defeat ended nothing. RECS now reads 0x26 as ('gs', 9). Isengard is
  unchanged (55's are zero). tools/test/orthanc-play.js tests it in the wide view. It walks across his trigger at
  372,599, writes his HP 0 and sets him dying as 0x08011330 does, then waits for the level change.
  - Live v347 (the game's own hall): variant 4 -> 3 and level 55, which is the story overwrite the guard is for.
  - v348 region: variant 4 stays 4, level 55 entry 1, and the hall lights; Aragorn's variant 2 -> 3 (his ending).
- 2 players: door-walk.js runs the page's own P2 follower (012's loop) after each test-driven frame, and tops both
  heroes' HP up before each door.
- Online pair (tools/test/online-pair.js, ROM=..., the backup save): hosted at Isengard (51) and in the Dunharrow camp
  (32), with the host walking. Both games stay in sync (same hashes before and after).
- v347 went live 2026-12-23 09:46Z (Jordan's go): 1798019176-5953 (the journey fix only).
- v348 build (Westfold + Orthanc) in lotrmod-work/site-v348: index.html, maps/x/R118data.wasm, R118.webp,
  M118data.wasm, M118g.png, M118r.png and R57data.wasm.
- Old 2-player issues, both also on live v347, so not caused by v348:
  - Saruman's death written from the test (HP 0, dying state; on both link cores) freezes him in state 6 in 2
    players, on live's own hall too. In 1 player the same write ends the level. Not yet tried with real hits.
  - A long 2-player door run (20+ level changes by test travel) ends in a wasm "unreachable" trap around
    Morgul/Morgai/Gorgoroth, on live too. Each of those doors passes on its own.
- Update to the two 2-player issues above (2026-12-23):
  - **The long-run engine trap was a test fault.** The test's level change and warps wrote only the first game's
    memory; door-walk.js and orthanc-play.js now write both link games. With that, the 23 doors that broke in the long
    run all pass in one run on v348, with no trap. Together with the first run's 34, all 57 doors pass in 2 players.
  - **Saruman's 2-player freeze is real, but only tested with the memory kill**, on live v347 and on v348 alike. Both
    games were moved this time, and the link traffic around his death is only button messages (type 0x13), so no
    link message is waiting. His update is the generic enemy routine 0x0801B9D0, which checks 0x03003BAC and so takes
    a 2-player branch. In 1 player the same write ends the level. A real-hit test can't be done yet: the hero's swings
    never reach him in either mode (the contact check 0x08014E08 is never called for him).

### Phase 4 item 2: interiors (2026-12-24, Stromme)
- Survey of the four interiors (tile set per level, from tools/join/cells.Level):
  - **Hornburg:** the game has no inside level. 44 (Campsite) and 45 (Caverns) are empty maps in the Fortress tile set.
  - **Minas Tirith's citadel:** 63 Court of Kings, 67 Steward's Tomb and 68 Denethor Fall each use a tile set of
    their own (0x89A35F4, 0x89C5818, 0x89C9B18), so no two can share one region. Each could be a region alone.
  - **Barad-dur's gate:** no level in the game (58 Black Gate, 59 Black Road, 60 North are outside).
  - **Cirith Ungol's tower:** 5 Tower (1024 x 960) and 4 Top Room (800 x 800) share the tower tile set 0x880C99C.
    Sam's way: 6 Ambush -> 9 Parapet -> 5 Tower -> 4 Top Room -> 7 Cirith Campsite. 8 Ledge and 9 Parapet use the
    Cirith Ungol tile set, as does the region (7, 12, 10, 13).
- **Cirith Ungol Tower region (v349 draft):** tools/region/cirith_in_gen.py and cirith_in.pack.json, on Orthanc's
  pattern. The Top Room is at the origin and the Tower below it at (0, 800), 32 x 55 cells, slot 5 with alias slot 4.
  - It needs 1076 layer A tiles, more than one set holds, so it has two zones: rows 0-24 and 25-54.
  - The alias start is at the Top Room's entry 1 spot (330, 212). Entry 0's own spot is on the stair edge, which the
    8 px walk grid reads as blocked.
  - 130108 bytes at 0x1E80000. banks: 0 walked-door overlaps.
  - Walked in the wide view: Parapet -> Tower and Tower -> Top Room in 1 player; Tower -> Top Room in 2 players.
  - The Top Room's way out to the Campsite is in a group the story spawns, so it isn't there on a plain visit. The
    original level behaves the same.
  - **Older issue:** the Parapet's door (9 -> 5) doesn't walk in 2 players from the test's start (266, 160), on
    v348 too. The Parapet is a plain level this build doesn't change.
- Plan order after the survey (coordinator, 2026-12-24): item 3 (special monsters design) next; then the citadel as
  three small regions, one per tile set (Court of Kings 63, Steward's Tomb 67, Denethor Fall 68), each with its
  doors; then item 4 (caves). The Hornburg's and Barad-dur gate's insides are new rooms from the game's own art at the
  full art bar, as later items after the caves.

### Phase 4 item 3: special monsters per region, design (2026-12-24, Stromme)
**How the game drops things** (read from gbarecomp's listing of the original code, toolchain/gen347; `dis.sh` in
lotrmod-work/survey prints a range):
- The drop routine 0x0803A6E8(enemy) runs for player 0/1 kills. It drops when rand(1,100) + row byte 0 (signed) > 45,
  so 45 means always. The row is at 0x08057F78 + kind * 8, read for kinds up to 0x52.
- Then the item roll 0x0803A77C(&item, player, find, kind) picks r = rand(byte 1 + 1, byte 2 + 100), with bytes 1
  and 2 signed:
  - r <= 45: gold or gems (0x0803ADF8);
  - 46-70: a potion or other plain thing (0x0803AE48);
  - 71-100: equipment (0x0803AE8C);
  - over 100: nothing.
  - So byte 2 = 0xE1 (-31) caps r at 69: never equipment. That's every beast's row (wargs 48/49, rats 55/56,
    spiders 44/59). Byte 1 = 70 means always equipment (the bosses' 2d46...).
- Equipment is magic when rand(1,100) <= row byte 3 + [0x0300415C] + a find bonus (0x0803ABB8-0x0803AC0A), capped at
  100. Then rand <= 10 takes the lower table entry and > 95 the higher one (per-level tables).
- LotrMod's Orc Head stub already sits at 0x0803A6EC (drop_stub), so the routine has a hook.

**Which kinds each region spawns:** tools/test/monster-survey.js puts the hero on every record of a level in the wide
build and reads the kinds of the enemies that come alive. Results are in lotrmod-work/survey/kinds-per-level.json, 44
levels. Kinds 0 and 1 also catch objects that aren't enemies, so they're left out.
- Most kinds come from one record (type, group r[16]) that always rolls that kind. For example 1a/1 is always 32,
  22/1 always 49, 1d/2 always 2, 20/1 always 51.
- Groups 19/1 roll 10-13 (Mordor orcs).
- Not read: 97, 103, 84 (timed out); 69 (Minas Tirith's region traps when the test puts the hero on its records); the
  shared slots 118-120 (no records found from the test's start).

**Design: one champion per region.** A champion is a kind the region already has, made stronger, with a lore title
and a sure reward. Each one stands once per save.
- **Placement:** a new record of the (type, group) that always rolls the chosen kind, at a lore spot in the region
  (pack.py option `champions`, records added like the arrivals). Nothing new is drawn: the kind's own sprite.
- **Strength:** when its object first comes alive, the page sets its hit points (+0x5A) to 4x the kind's (at most
  1000) and sets a champion mark in the object. The mark is a byte to be picked from the object's unused ones, checked
  across all kinds. In 2 players the page writes both link games.
- **Reward:** the drop hook sees the mark and uses a champion row instead of the kind's: always drops (45), always
  equipment (byte 1 = 70) and always magic (byte 3 = 100). Then two plain rolls with the kind's own row (gold, gems,
  potions). This goes in the engine (drop_stub), the same in every mode.
- **Experience:** 3x the kind's, through the same kill path.
- **Once per save:** beaten champions are kept as bits in the save doc ("champions", one bit per region). A beaten
  champion's record isn't spawned again.
- **Title:** shown like the region name banner when the champion first comes on screen, e.g. "Gorbag of Minas Morgul".

**Per region** (kind: hit points from the stats table; the record that rolls it; the champion's hit points):
| Region | Kind (HP) | Record | Champion | Title (lore) |
|---|---|---|---|---|
| Isengard | 49 (250) | 22/1 | 1000 | Warg-chief of Isengard (the wolf-riders) |
| Fangorn | 30 (220) | 19/15 | 880 | Tree-feller of Isengard, at the forest's edge |
| Helm's Deep | 34 (40) | 1a/3 | 160 | Uruk standard-bearer of the Deeping Wall |
| Edoras | 33 (13) -> 32 (45) | 1a/1 | 180 | Orc raid-captain of the Westemnet |
| Dunharrow | 4 (56) | 1d/4 | 224 | Hillman chieftain under the Dwimorberg |
| Dimholt | 2 (72) | 1d/2 | 288 | The Dead Captain at the Door |
| Anorien | 38 (95) | 1c/1 | 380 | Beacon-breaker of Amon Din |
| Pelennor Camps | 51 (144) | 20/1 | 576 | Chieftain of the Black Serpent (the Haradrim lord Theoden slew) |
| Pelennor | 50 (44) | 20/0 | 176 | Southron standard-bearer |
| Minas Tirith | 39 (350) | 16/0 | 1000 | Troll of Grond, at the Gate |
| Anduin | 46 (170) | 1e/1 | 680 | Corsair captain of Umbar |
| Pelargir | 45 (45) | 1e/0 | 180 | Ship-master of the Corsair fleet |
| Harlond | 72 (250) | 2f/7 | 1000 | Southron beast-master of the quays |
| White Mountains | 40 (250) | 16/1 | 1000 | Hill-troll of the Ered Nimrais |
| Morgul Vale | 32 (45) | 1a/1 | 180 | Orc-captain of the Morgul host |
| Cirith Ungol | 2 (72) | 1d/2 | 288 | Gorbag of Minas Morgul |
| Cirith Ungol Tower | 19 (200) | 19/4 | 800 | Shagrat, Captain of the Tower |
| Gorgoroth | 19 (200) | 19/4 | 800 | Uruk overseer of the Orc Road |
| Mount Doom | 27 (150) | 19/12 | 600 | Slave-driver of Orodruin |
| Black Road | 40 (250) | 16/1 | 1000 | Troll of the Morannon |
| Paths of the Dead | 49 (250) | 22/1 | 1000 | Grey hound of the Paths |
| Mines of Moria | 42 (74) | 21/1 | 296 | Goblin chief of the Dwarrowdelf |
| Orthanc | 32 (45) | 1a/1 | 180 | Captain of Orthanc's guard |
| Westfold, Wold, Eastfold | 32 / 34 | 1a/1, 1a/3 | 180 / 160 | Dunland raider-chiefs (after a survey of these slots) |
- Regions with a story boss (Amon Sul's wraiths, Shelob, the Witch-king, the Steward's Tomb) keep only their boss.
- **Open, to check at build time:**
  - each champion kind's sprite, with a picture of the champion alone (the survey's pictures show the whole screen);
  - the unused object byte for the mark;
  - that 4x hit points stay under the kind's 16-bit cap and the HUD's boss bar;
  - online play: the mark and hit points written in both games before the first hit.
- **Build order:** the engine hook and the save bits first; then one region at a time, starting with Cirith Ungol
  (Gorbag and Shagrat: lore names, small regions to test). Each one is tested in 1P, 2P and online, with the reward
  checked on the ground.

### Champions built: v350 draft (2026-12-24, Stromme)
**Changed design (coordinator, from Jordan's farming plan):**
- Champions come back like the camps: their records are the region's own, so they refill when the region loads again.
- The first kill is kept and gives the bigger reward; later kills give the normal champion reward.

**Engine** (recomp/link/link_main.cpp, namespace champ; recomp/link/champpatch.py; regen-win.sh runs it after
genpatch.py). The v350 engine is the v347 generated code with the two patched shards and link_main recompiled
(toolchain/build350.sh, relink350.sh). The page loads it as ?v=350.
- **Finding the champion:** each frame, every running game looks up the champion's record by type, group and
  position in the level's record table (0x03003234). Link games run this after each frame; 1-player games run it
  from the picture callback.
- **Toughness:** when the record's object first shows fresh hit points (its kind's, or up to twice that in
  2-player games), they become 4x, at least 300 and at most 1500. That happens once per object per visit. A visit
  starts when the game is in play with no level change pending (0x41F0 bit 7).
- **Drop:** the drop routine's entry calls rotk_champ_drop_enter(enemy). For a champion it writes the champion row
  into the kind's drop row: always drops (45), always equipment (70), always magic (100). The row goes back on the
  next drop or frame.
  - The record lets go of its object frames before the drop, so the champion stays known until the region changes
    or the record holds another object. The kind is checked too.
- **First kill:** the bit isn't yet set in 0x0203FFB0, so it sets the bit, and the magic roll's rand(1,100) at
  0x0803AC1E becomes 100, the higher table entry.
- **For the page:** 0x0203FFB4 = id + 1, | 0x80 on a first kill. 0x0203FFB5 = the champion in view. 0x0203FFB6 =
  the visit count, for tests.

**Page** (048-championsjs.html):
- The title banner shows when a champion comes in view, and "Champion defeated" ("First victory") when one falls.
- First kills are kept in localStorage "rotk-champions" (this device) and ORed back into 0x0203FFB0 in both games.

**Champions:**
- Gorbag of Minas Morgul (kind 32, record 1a/1 at 710, 7645 on the Stairs) and Shagrat, Captain of the Tower
  (kind 19, record 19/4 at 512, 566 in the Top Room).
- Gorbag's record spawns only after the Stairs' groups wake. A real walk up the Stairs does that; the test sweeps
  the nearby records first (PRESWEEP=1).
- The Pass record first picked (19/5) never spawns, and region 7 has no 1d/2 records.

**Tests** (tools/test/champion-test.js; MEMKILL=1 fells the foe through the game's dying path: hit points 0,
state 6, +0x64 bit 1):
- 1 player: both pass.
  - Shagrat: 800 HP, his title shown, first kill 0x82, a magic drop (blue name). On the next visit: 800 HP again,
    kill 0x02.
  - Gorbag: 300 HP, a magic shield on his first kill.
- 2 players: 4 of 4 kills pass (Gorbag 300, Shagrat 1200 from his 2-player 300).
- Online (online-pair.js, LEVEL=7, PROBE champion-online-probe.js):
  - Gorbag spawns with 300 HP and his title in both games, and both pages' hash checks match before and after.
  - The kill couldn't be driven online: the memory kill stays in state 6 with no drop, and the test's swings don't
    land (as in the 1-player key test). The drop code is the same engine path the 2-player link games pass.
- In 2 players both games run the drop (the game's own rule), each in its own game with the rolls kept in step.

**Added after the coordinator's v350 review (2026-12-24):**
- **Experience x3:** champpatch.py also calls rotk_champ_xp(enemy r3, xp r0) before the two calls that give a kill's
  experience (0x08011A58, 0x08011A7C). The line goes before the call's label, so a yield and resume can't apply it
  twice. Test: Shagrat's 185 became 555, on every kill (engine counter 0x0203FFB7, last base 0x0203FFB8, for tests).
- **First kills per hero in the account copy:** 045-campfirejs.html keeps champ[hero] = [bits, time] beside the
  campfires and journeys, in localStorage "rotk-campfires" and the account doc campfires (field champ). Copies merge
  by OR per hero. The page sets 0x0203FFB0 to player 1's hero's bits when the hero changes, and only adds bits
  otherwise. Online the pages only add, so they meet at the union. A kill adds the bit for every hero on the page
  (both in local 2 players). Tested in 1 player: champ {"p0s0": [3, ...]} after both kills.

**v350 as an engine update (Stromme's emsdk; v347's engine was built in the cloud):**
- Champions: 1P 4/4 and 2P 4/4; door-walk 12/12; camp-journey 17/17 (camp load, journey, save on exit, menu save,
  account copy).
- Campfire travel (tools/test/campfire-travel.js; online with campfire-online-probe.js): 1P 3/3, 2P 3/3 (both
  heroes by the fire), and online both games at the Cirith camp with matching hashes.
- update-tests.sh on this PC: walk-1p, cards, online sync and the 1P doors pass.
  - Its 2-player walk (region-walk.js P2) doesn't start since the v345 hub, on v347's engine as well. 2-player
    starts are covered by champion-test, campfire-travel and engine-speed, which go through the hub.
  - Its save-load expects level 51 after the reload. Since v346 a load wakes in the camp (32), on v347's engine too.
  - The tests now take ROM and SAVE from env and press the hub's Play offline.
- hubtest.js: the same screens and page errors (Failed to fetch, WakeLock) on v347's and v350's builds.
- **Frame time** (tools/test/engine-speed.js: the engine's own tick, 600 frames x 3, best):

  | Mode | Levels | v347 engine (ms) | v350 engine (ms) |
  |---|---|---|---|
  | 1P | 51, 7, 5, 32, 71 | 6.10, 5.74, 3.56, 8.69, 7.16 | 6.12, 5.65, 3.49, 8.58, 7.10 |
  | 2P | 51, 7, 32 | 5.45, 5.51, 7.91 | 5.48, 5.50, 8.03 |

  The difference is within 1.5% everywhere (noise on this PC). No regression.

**Not done yet:**
- The 3D World mark for first kills.

### Minas Tirith's citadel as three small regions: v351 draft (2026-12-24, Stromme)
- **Regions:** tools/region/citadel_gen.py with citadel63/67/68.pack.json. Each level is alone in its own slot, at
  the region's origin, so scripts, entries and doors keep the level's own coordinates.
  - The added cells past the right and bottom edges are the map's own empty tile:
    - the sky key tile (63: 24, 68: 20) round the Court and the Fall;
    - the Tomb's dark stone (its corner front tile) round the Tomb.
  - A first try redrew the outside from the edge tiles, as Orthanc's does. Here the edges are walls and roofs, and it
    came out as a jumble of wall pieces.
- **Sizes and places:**

  | Region | Cells | Size | At |
  |---|---|---|---|
  | Court of Kings (63) | 38 x 20 | 71540 | 0x1E80000 |
  | Steward's Tomb (67) | 30 x 29 | 56764 | 0x1C80000 |
  | Denethor Fall (68) | 20 x 24 | 21672 | 0x1EC0000 |

  - Minas Tirith (71's door) is in the first half, so the Court is in the second.
  - The Fall's neighbours are the Court and the Tomb, so it shares no bytes with either.
- **The packer:** tools/region/level_scripts.py now lets a record type with unknown references (the Tomb's and the
  Fall's 0x27) pass unchanged when nothing is renumbered or moved: one level at the origin.
- **Test** (tools/test/citadel-test.js; arrivals by the game's level change):
  - In 1P and 2P, the Tomb (entry 0), the Fall (entry 0) and the Court (entry 0) load as the regions (map width 30, 20
    and 38 cells), with both heroes at their entry spots.
  - The Court's entry 1 (24, 271) lies by its story door to 60 (5, 295, group 1), and the game goes on to the Black
    Road in both modes.
  - The Court's door to the Tomb (975, 245) is in group 2, which the story spawns, so a plain visit can't walk it, as
    in the game. The Tomb -> Fall and Fall -> Court moves are story level changes (op 19).
  - Control on v350 (the plain levels): the Tomb and the Fall arrive at the same spots, with widths 22 and 10.
