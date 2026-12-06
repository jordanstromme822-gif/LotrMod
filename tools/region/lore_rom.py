"""A copy of the ROM with the page's lore palettes in it (Dunharrow, 2026-12-05).

python3 tools/region/lore_rom.py ROM OUT.gba

The Play Room writes recoloured level palettes over the ROM's at load (window.__LORE.pals in the page's buildgame
module, recomp/page/src/007-buildgame.js: the purple areas in Tolkien-lore colours). A region whose levels are among
them (Dunharrow's 30-34) must be built from this copy, so its ground tones are picked by the colours players see
(with the ROM's purple ones no tile passes the tone tests). Only the palettes change; the tiles and maps are the same.
Keep OUT with the ROM (never in the repo or project files).
"""
import json, os, sys
rom, out = sys.argv[1:3]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'recomp', 'page', 'src', '007-buildgame.js'), encoding='utf-8').read()
i = src.index('window.__LORE = ') + len('window.__LORE = '); L = json.loads(src[i:src.index(';\n', i)])
r = bytearray(open(rom, 'rb').read())
for a, h in L['pals']:
    o = int(a, 16) - 0x08000000; b = bytes.fromhex(h); r[o:o + len(b)] = b
open(out, 'wb').write(r)
print('lore palettes', len(L['pals']), '->', out)
