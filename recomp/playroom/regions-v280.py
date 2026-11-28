"""Play Room v280: per-region loading. Takes the Isengard region's game data (the REGION text, ~2.5 MB) out of the page
into maps/x/R51data.wasm and puts recomp/playroom/regions.js in, which fetches it as the page opens and writes it into
the game's ROM just before each engine starts (1-player/P2 and online).

python3 recomp/playroom/regions-v280.py IN.html OUT.html OUT_REGION_BIN
"""
import base64, os, sys
src, out, binout = sys.argv[1:4]
here = os.path.dirname(os.path.abspath(__file__))
html = open(src, encoding='utf-8').read()
head = 'const REGION = Uint8Array.from(atob("'
i = html.index(head); j = html.index('")', i + len(head))
data = base64.b64decode(html[i + len(head):j])
tail = '"), (c) => c.charCodeAt(0));'
assert html[j:j + len(tail)] == tail
html = html[:i] + 'const REGION = new Uint8Array(%d);   // v280: the data is maps/x/R51data.wasm, put in by regions.js' % len(data) + html[j + len(tail):]
open(binout, 'wb').write(data)
def once(a, b):
    global html
    assert html.count(a) == 1, (a, html.count(a))
    html = html.replace(a, b)
once('    const rom = game.slice();\n', '    await window.__regionsIn(game);   // v280: region data (regions.js)\n    const rom = game.slice();\n')
once('    const rom = window.__linkRom(game);\n', '    await window.__regionsIn(game);   // v280: region data (regions.js)\n    const rom = window.__linkRom(game);\n')
js = open(os.path.join(here, 'regions.js'), encoding='utf-8').read().replace('__SIZE51__', str(len(data)))
tag = '<script id="regionsJs">\n'
if tag in html:
    a = html.index(tag) + len(tag); b = html.index('</script>', a); html = html[:a] + js + html[b:]
else:
    a = html.index('<script id="seamlessJs">\n')
    html = html[:a] + tag + js + '</script>\n' + html[a:]
open(out, 'w', encoding='utf-8').write(html); print('ok', len(html), 'region', len(data))
