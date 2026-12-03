#!/usr/bin/env python3
"""Build the Play Room page from its modules (Phase 1.5, 2026-12-03).

    python3 tools/page/build.py MODULE_DIR OUT.html [--check LIVE.html]

Joins MODULE_DIR/NNN-*.(html|js|css) in number order, dropping each module's generated header (its leading "//@ " or
"<!--@ " lines). --check compares the result with a page (e.g. the live one) and exits 1 with the first differing
module if they differ, so modules that drifted from the live page (another thread published by patching the page) are
caught before anything is built on them: re-split the live page then (tools/page/split.py).
"""
import os, re, sys

d, out = sys.argv[1], sys.argv[2]
files = sorted(f for f in os.listdir(d) if re.match(r'\d{3}-.*\.(html|js|css)$', f))
parts = []
for f in files:
    t = open(os.path.join(d, f), encoding='utf8', newline='').read()
    lines = t.split('\n'); k = 0
    while k < len(lines) and (lines[k].startswith('//@ ') or lines[k].startswith('<!--@ ')): k += 1
    parts.append((f, '\n'.join(lines[k:])))
page = ''.join(p for _, p in parts)
open(out, 'w', encoding='utf8', newline='').write(page)
print('built', out, len(page.encode('utf8')), 'bytes from', len(parts), 'modules')
if '--check' in sys.argv:
    live = open(sys.argv[sys.argv.index('--check') + 1], encoding='utf8', newline='').read()
    if live == page: print('same as', sys.argv[sys.argv.index('--check') + 1]); sys.exit(0)
    at = next((i for i, (x, y) in enumerate(zip(live, page)) if x != y), min(len(live), len(page)))
    pos = 0
    for f, p in parts:
        if pos + len(p) > at: print('differs from the page first in', f, '(page line %d)' % (live[:at].count('\n') + 1)); break
        pos += len(p)
    sys.exit(1)
