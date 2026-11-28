"""Play Room v279: the one engine rebuilt with the save-on-exit hooks compiled in (recomp/link/autosavefuncs.py), so
2-player and online games can save on exit too. Bumps the engine cache keys (local games and online) to ?v=279.
Run after autosave-v278.py (which puts in the current autosave.js).

python3 recomp/playroom/engine-v279.py IN.html OUT.html
"""
import sys
src, out = sys.argv[1:3]
html = open(src, encoding='utf-8').read()
def once(a, b):
    global html
    if b in html: return
    assert html.count(a) == 1, (a, html.count(a))
    html = html.replace(a, b)
once('const V = isLink ? "?v=247" : "?v=hd2";', 'const V = isLink ? "?v=279" : "?v=hd2";   // v279: save on exit compiled in (autosavefuncs)')
once('const V = "?v=209";', 'const V = "?v=279";')
open(out, 'w', encoding='utf-8').write(html); print('ok', len(html))
