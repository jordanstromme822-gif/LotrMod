"""Play Room v281: load a region's data while playing. Puts the v281 recomp/playroom/regions.js in (1-player games
start without waiting for the region files; each one goes into the running game when it arrives, and the game holds
at a door into a region until its data is in), makes 2-player engines take the data before they start (P2 joining
too), and moves to engine v281 (rotk_rom/rotk_rom_size exports, recomp/link/shim-one.cpp).

python3 recomp/playroom/regions-v281.py IN.html OUT.html   (IN = the v280 page)
"""
import os, sys
src, out = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
html = open(src, encoding='utf-8').read()
def once(a, b):
    global html
    assert html.count(a) == 1, (a, html.count(a))
    html = html.replace(a, b)
once('    await window.__regionsIn(game);   // v280: region data (regions.js)\n    const rom = game.slice();\n',
     '    await window.__regionsIn(game, false);   // v281: what has arrived; the rest goes in while playing (regions.js)\n    const rom = game.slice(); window.__regionsTrack(rom);\n')
once('      const romE = linkCfg ? window.__linkRom(rom) : rom;\n',
     '      if (linkCfg) await window.__regionsIn(rom);   // v281: 2-player games take all region data before they start\n      const romE = linkCfg ? window.__linkRom(rom) : rom;\n')
once('const V = isLink ? "?v=279" : "?v=hd2";', 'const V = isLink ? "?v=281" : "?v=hd2";   // v281: rotk_rom (region data while playing)')
once('const V = "?v=279";', 'const V = "?v=281";')
size = html.split('const REGION = new Uint8Array(')[1].split(')')[0]
js = open(os.path.join(here, 'regions.js'), encoding='utf-8').read().replace('__SIZE51__', size)
tag = '<script id="regionsJs">\n'
a = html.index(tag) + len(tag); b = html.index('</script>', a); html = html[:a] + js + html[b:]
open(out, 'w', encoding='utf-8').write(html); print('ok', len(html), 'region', size)
