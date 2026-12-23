# LotrMod

Tools and notes for modding **The Lord of the Rings: The Return of the King** (Game Boy Advance,
USA/Europe, game code `BLRE`) and playing it together online.

The game itself is **not** in this repository and never should be. Mods are shared as patch
files (`.bps`) that each player applies to their own copy.

## What works so far

- Run the game headless in an emulator with scripted button presses, screenshots,
  RAM dumps, save states and write-watchpoints (`tools/run.c`).
- Dump all in-game text in all 5 languages (`tools/text.py`).
- Change any hero's starting attributes, all 8 heroes (`tools/heroes.py`).
- Grow the game file from 16 MB to 32 MB for extra room (`tools/expand.py`).
- Make and apply patches: BPS for any size (`tools/bps.py`), IPS for the original 16 MB size (`tools/ips.py`).

See [docs/findings.md](docs/findings.md) for what we know about how the game is built.

## Setup (Linux, or WSL on Windows)

```sh
sudo apt-get install libmgba-dev python3 python3-pil
gcc -O2 -o tools/run tools/run.c -lmgba
```

## Windows build box (the wide engine without Linux, 2026-12-23)

The wide engine (rotk-link) can be rebuilt on Windows with Git Bash, node and Python 3.12, in a toolchain folder outside
the repo (`TC`, default `C:/Users/jorda/lotrmod-work/toolchain`):
- emsdk (latest) with its own cmake and ninja; `$TC/env.sh` puts them on PATH.
- gbarecomp at 351572f with its submodules, copied to `$TC/gbr` and patched in the order the Linux build uses (pc-and-web,
  link, smooth, engine-speed-v116, multiplayer-slice-speed, cpu-speed, obj-ext, oam-ext, the skin's PPU and web host
  parts, link-speed, link-alu-yield, one-game-partner, engine-speed-v236).
- gba_recompile built for node (emcmake, `-DGBARECOMP_WEB_HOST=ON`, `-sNODERAWFS`), the recompiled BIOS (`cobios_gen`)
  and the web runtime libraries (`weblinkrt`, plus `rtmix` with runtime.cpp built without wasm exceptions).
- The page ROM: `node tools/test/dump-rom.js SITE ROM page.gba` (it stays on the PC, never in the repo).
- Then `CONFIG=<a published wide/game-link.txt> bash recomp/link/one/regen-win.sh page.gba <tag>`. emsdk's LLVM has no
  ARM target, so the hook entries come from a published game-link.txt instead of the entry scripts.

Headless checks against a local copy of the site: `tools/test/door-walk.js` (every door between regions, 1 or 2
players; the door list from `door-graph.py --json` and `door-plan.py`) and `tools/test/orthanc-play.js`.

## Examples

```sh
# Grow the game to 32 MB, give Aragorn 50 Courage, and make a patch you can share
python3 tools/expand.py rotk.gba work.gba
python3 tools/heroes.py work.gba modded.gba gimli strength 40 legolas accuracy 45
python3 tools/heroes.py work.gba modded.gba --all +10
python3 tools/bps.py make rotk.gba modded.gba aragorn-courage.bps

# Apply someone's patch to your own copy
python3 tools/bps.py apply rotk.gba aragorn-courage.bps rotk-modded.gba

# Dump the English text
python3 tools/text.py rotk.gba 0 > text-en.txt
```

Patches can also be applied with Floating IPS on Windows or the
"Rom Patcher JS" web page, and the result plays in any GBA emulator (mGBA recommended).

## Plan

1. **Map the game file** (this step): text, hero stats, player 2, tooling.
2. **First mods:** stats, abilities, text and graphics as patch files.
3. **Bigger mods:** new characters and abilities by changing the game's code.
4. **Online multiplayer:** link-cable play over the internet with an emulator, and
   a look at whether 4 players is possible.
