# Play Room page modules (v294)

Built by `python3 tools/page/build.py recomp/page/src OUT.html`; made by tools/page/split.py. Lines = page lines. ROM = ROM offsets the module writes; RAM = game IWRAM/EWRAM offsets it touches.

| module | lines | feature | ROM | RAM |
|---|---|---|---|---|
| 000-head.html | 582 | page head and the Play Room stylesheet |  |  |
| 001-emulatorjs-css.css | 1617 | EmulatorJS 4.2.3 stylesheet (GPL-3.0), inlined |  |  |
| 002-body.html | 75 | page markup: setup screen, stage, menus |  |  |
| 003-part.js | 18 | Hero table written by tools/heroes.py: 8 heroes x 16 bytes at ROM 0x9E700 (freed Spanish t |  |  |
| 004-rotk-enhance-glsl.js | 102 | ROTK_ENHANCE_GLSL |  |  |
| 005-hero-stats-hook-tools-heroes-py-the-g.js | 188 | Hero stats hook (tools/heroes.py): the game's "set starting attributes" function jumps to  |  |  |
| 006-v179-the-one-engine-is-built-from-the-pa.js | 2 | v179: the one engine is built from the page ROM itself, so P2 games get it unchanged (all  |  |  |
| 007-buildgame.js | 294 | Skip the copyright and company logo screens: both routes into state 2 (copyright) go to st | 150 |  |
| 008-keep-the-sound-on-jordan-2026-11-09.js | 63 | Keep the sound on (Jordan, 2026-11-09: "Audio doesn't work"). Phones suspend or interrupt  |  |  |
| 009-mp-a-2-player-session-see-play-togeth.js | 1630 | mp: a 2-player session (see "Play together"), or null for solo play. |  | 0 iw, 1 ew |
| 010-play-together-online-2.js | 145 | ---------------- Play together: online 2-player link play (Jordan, 2026-11-06) ----------- |  |  |
| 011-wide-4-3-60-fps-the-p.js | 304 | ---------------- Wide 4:3, 60 fps: the PC app's engine in the page (Jordan, 2026-11-07) -- |  |  |
| 012-widep2.js | 700 | Each call (1 player, then again when P2 joins) gets its own timers; dispose() stops them. |  |  |
| 013-sharp-hd-for-the-wide-view-jordan-2026.js | 107 | Sharp HD for the wide view (Jordan, 2026-11-07: "Upgrade graphics"): the same passes as Cl |  | 2 iw, 0 ew |
| 014-v247-sky-through-the-day.js | 35 | v247 sky through the day: each outside level's sky colours (its sky palette bank) move bet |  | 2 iw, 2 ew |
| 015-v258-torches-in-iron-sconces-on-some-pil.js | 75 | v258 torches in iron sconces on some pillars at night (see recomp/playroom/torches-v258.py |  |  |
| 016-v177-jordan-2026-11-16.js | 26 | Enemies in 16 facings (v177, Jordan 2026-11-16: "Next do enemies"): their in-between pictu |  |  |
| 017-v183-one-game-p2.js | 60 | v183: one-game P2 (the second game is switched off): only P1's game, whose queue is the on |  | 3 iw, 3 ew |
| 018-v236-60-fps-smoothing-steps-down-only-wh.js | 81 | v236: 60 fps smoothing steps down only while the screen can't keep up (the engine's ticks  |  | 1 iw, 1 ew |
| 019-v202-bolt-tip-and-bow-per-picture.js | 63 | v202: bolt tip and bow per picture (tools/xbbig/xbbig.json, 32x32 sprite pixels; the sprit |  |  |
| 020-makesharphd.js | 440 | v235: the 3x HD picture is scaled to the screen's own pixels here (Catmull-Rom + contrast- |  |  |
| 021-page-side-of-the-wide-view-engine-pictu.js | 6 | Page side of the wide-view engine: pictures, buttons and sound go through one shared block |  |  |
| 022-impact-effects-jordan-2026-11-17-i-l.js | 249 | Impact effects (Jordan, 2026-11-17: "I love Gandalf's aura, can you do a full overhaul on  |  |  |
| 023-gandalf-s-always-on-shield-and-lightning.js | 661 | Gandalf's always-on Shield and Lightning Blade (Jordan, 2026-11-20; idea from a knight-mag |  |  |
| 024-v213-gold-border-on-better-gear.js | 84 | v213 Gold border on better gear (Jordan, 2026-11-20: "items in your inventory that have a  |  |  |
| 025-v255-isengard-s-mountains.js | 299 | v255 Isengard's mountains (tools/region/mountains.py): ridges grown from the game's own mo |  | 1 iw, 1 ew |
| 026-v247-orthanc-s-four-horns.js | 73 | v247 Orthanc's four horns (tools/region/orthanc): drawn from the tower's own tiles as a la |  | 1 iw, 0 ew |
| 027-widehost.js | 175 | Canvas size = the picture area in the screen's own pixels (checked on resize and turning t |  |  |
| 028-gbrhost.js | 313 | Story map (Jordan, 2026-11-09): every hero's story as a grid, left to right, one block per |  | 1 iw, 0 ew |
| 029-hud-icons-backpack-step-1-jordan-2026.js | 42 | HUD icons (Backpack step 1, Jordan 2026-11-12): Ent Water, Fresh and Dried Kingsfoil at th |  | 3 iw, 0 ew |
| 030-hd-backpack-jordan-2026-11-12-stop-l.js | 301 | HD Backpack (Jordan, 2026-11-12: "Stop limiting to gba"): see recomp/playroom/hd-backpack. |  | 13 iw, 12 ew |
| 031-v203-hd-forge-shrine.js | 613 | v203 HD Forge / Shrine (Jordan, 2026-11-20: "There are no items for sale, you could random |  | 11 iw, 4 ew |
| 032-v206-take-attribute-points-back-any-time.js | 76 | v206 Take attribute points back any time (Jordan, 2026-11-20: "stats placed should allow m |  | 7 iw, 0 ew |
| 033-function-itempanel.js | 62 | Frodo and Legolas (Jordan, 2026-11-10): their arrow slots push the game's text under the s |  | 9 iw, 2 ew |
| 034-online-in-wide-jordan-2026-11-08-the.js | 172 | Online in Wide (Jordan, 2026-11-08): the same lockstep as the Classic link below (each pag |  | 3 iw, 0 ew |
| 035-startlinked.js | 154 | Sound: this player's GBA only. |  | 3 iw, 0 ew |
| 036-main-script-end.html | 1 | end of the main script |  |  |
| 037-between-scripts.html | 2 | markup between scripts |  |  |
| 038-script.html | 67 | v208 Fire Arrows on Frodo's Bolt Trap (Jordan, 2026-11-20): "fire arrows should make a sma |  |  |
| 039-hdmenusjs.html | 530 | HD menus (Jordan, 2026-11-20: "Modernize and update all menus", with three example picture |  | 4 iw, 3 ew |
| 040-hdpagesjs.html | 524 | v224 "Modern classic" (Jordan, 2026-11-20: "Can we upgrade the stat menu skills menu and i |  | 9 iw, 0 ew |
| 041-world3djs.html | 804 | 3D World (Jordan, 2026-11-20: "a fully interactive interconnected 3d model of each charact |  |  |
| 042-regiondoors.html | 1 | one-line script |  |  |
| 043-regionsjs.html | 102 | Per-region loading. A region's game data (tools/region/pack.py region.bin: the BMP2 zone t |  |  |
| 044-seamlessjs.html | 517 | Seamless journey, one big level (Jordan, 2026-11-20: "Interconnect each level in a 3Dimens |  |  |
| 045-campfirejs.html | 301 | Campfire travel (plan Phase 2: "Campsites unlock when you enter their area after its quest |  | 7 iw, 0 ew |
| 046-savebackupjs.html | 48 | Save backups (v277, plan Phase 2 "save migration before save-on-exit"). Save on exit will  |  |  |
| 047-autosavejs.html | 101 | Save on exit (v278, plan Phase 2; Jordan: "auto-save on exit with no save screen (like Dia |  | 2 iw, 0 ew |
| 048-droplabelsjs.html | 152 | v263 Item names on the ground, Diablo 2 style (Jordan, 2026-11-24: "items dont even displa |  |  |
| 049-page-end.html | 1 | markup between scripts |  |  |
