#!/usr/bin/env python3
"""Split the Play Room page into modules (Phase 1.5, 2026-12-03).

    python3 tools/page/split.py INDEX.html OUTDIR [--version vNNN]

Writes OUTDIR/NNN-slug.(html|js|css), one per piece of the page, plus OUTDIR/MODULES.md (the list with what each touches).
tools/page/build.py OUTDIR OUT.html puts them back together byte for byte.

Where the page is cut:
  - the HTML around the scripts: head + main style, the inlined EmulatorJS stylesheet, the body markup
  - the main script: at top-level statements (two-space indent) that follow a finished statement, with the comment block
    above a statement kept with it; pieces under 40 lines join the one before unless they start with a feature comment
    (a version or tools/ name), so each module is one feature or one large function (startGame, wideP2 ...)
  - every later <script id=...> is its own module (hdMenusJs, seamlessJs, campfireJs ...)
Each module starts with a header of lines beginning "//@ " (or "<!--@ " for HTML) that build.py drops:
  feature, where it was cut from, ROM offsets it writes, game RAM it touches (IWRAM/EWRAM offsets), window.__ names it
  sets and reads, page element ids it looks up. The header is generated: re-run split.py rather than editing it.
"""
import os, re, sys


src_path, out = sys.argv[1], sys.argv[2]
ver = sys.argv[sys.argv.index('--version') + 1] if '--version' in sys.argv else '?'
text = open(src_path, encoding='utf8').read()
L = text.split('\n')   # the page ends without a trailing newline after </html>? keep exact: join with '\n'

def find(pred, start=0):
    for i in range(start, len(L)):
        if pred(L[i]): return i
    raise SystemExit('split.py: page layout not recognised')

# HTML pieces and script spans (0-based line ranges, end exclusive)
main_style_end = find(lambda l: l.startswith('</style>')) + 1
ejs_end = find(lambda l: l.startswith('</style>'), main_style_end) + 1
main_open = find(lambda l: l == '<script>', ejs_end)
main_close = find(lambda l: l == '</script>', main_open)
pieces = [('head', 'html', 0, main_style_end, 'page head and the Play Room stylesheet'),
          ('emulatorjs-css', 'css', main_style_end, ejs_end, 'EmulatorJS 4.2.3 stylesheet (GPL-3.0), inlined'),
          ('body', 'html', ejs_end, main_open + 1, 'page markup: setup screen, stage, menus')]

# main script: cut points
FEAT = re.compile(r'^\s*//.*\b(v\d{2,3}[a-z]?\b|tools/)')
def stmt_end(p): return re.match(r'^ {0,2}\S', p) and not p.lstrip().startswith('//') and re.search(r'([;}]|\}\)\(\);|\);)\s*(//.*)?$', p)
cuts = [main_open + 1]
for i in range(main_open + 2, main_close):
    l = L[i]
    if not re.match(r'^  \S', l) or l.startswith(('  }', '  )', '  ]')): continue
    j = i - 1
    while j > main_open and not L[j].strip(): j -= 1
    if L[j].lstrip().startswith('//'):
        continue   # inside a comment block: the cut goes above the block (handled when the block's first line comes up)
    if not stmt_end(L[j]): continue
    cuts.append(i)
# comment blocks: a cut before a statement whose comment block starts at indent 2 right after a finished statement
cuts2 = set(cuts)
for i in range(main_open + 2, main_close):
    if re.match(r'^  //', L[i]):
        j = i - 1
        while j > main_open and not L[j].strip(): j -= 1
        if stmt_end(L[j]): cuts2.add(i)
cuts = sorted(cuts2)
# drop a cut that falls inside a comment block that already has a cut at its top
clean = []
for c in cuts:
    if clean and all(L[k].lstrip().startswith('//') or not L[k].strip() for k in range(clean[-1], c)): continue
    clean.append(c)
spans = list(zip(clean, clean[1:] + [main_close]))
merged = []
for a, b in spans:
    first = next((L[k] for k in range(a, b) if L[k].strip()), '')
    if merged and (b - a < 40) and not FEAT.match(first) and (merged[-1][1] - merged[-1][0] < 400):
        merged[-1] = (merged[-1][0], b)
    else:
        merged.append((a, b))
for a, b in merged:
    pieces.append((None, 'js', a, b, None))
pieces.append(('main-script-end', 'html', main_close, main_close + 1, 'end of the main script'))

# later scripts
i = main_close + 1
while i < len(L):
    l = L[i]
    m = re.match(r'<script(?: id="(\w+)")?>', l)
    if m:
        if l.rstrip().endswith('</script>'):
            pieces.append((m.group(1) or 'inline-script', 'html', i, i + 1, 'one-line script')); i += 1; continue
        e = find(lambda x: x == '</script>', i + 1)
        pieces.append((m.group(1) or 'script', 'html', i, e + 1, None)); i = e + 1; continue
    k = i
    while k < len(L) and not re.match(r'<script', L[k]): k += 1
    pieces.append(('page-end' if k >= len(L) else 'between-scripts', 'html', i, k, 'markup between scripts')); i = k
assert sum(b - a for _, _, a, b, _ in pieces) == len(L), 'split.py: pieces do not cover the page'

def slug(s):
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    return s[:40].rstrip('-') or 'part'
def name_of(a, b):
    for k in range(a, b):
        t = L[k].strip()
        if not t: continue
        m = re.match(r'(?:async\s+)?function\s+(\w+)|(?:const|let|var)\s+(\w+)|window\.(\w+)\s*=', t)
        if m: return next(g for g in m.groups() if g)
        if t.startswith('//'):
            mm = re.search(r'\b(v\d{2,3}[a-z]?)\b[:,]?\s*([^(.;:]{0,40})', t)
            if mm: return mm.group(1) + ' ' + mm.group(2)
            return t.lstrip('/ ')[:40]
        return t[:30]
    return 'part'

def touches(a, b):
    body = '\n'.join(L[a:b])
    rom = sorted(set(re.findall(r'game(?:\.set\([^;]*?,\s*|\[)(0x[0-9A-Fa-f]{3,7})', body)), key=lambda x: int(x, 16))
    iw = sorted(set(re.findall(r'\b(?:iw|iw0|iw2|b)\s*\+\s*(0x[0-9A-Fa-f]{2,5})', body)), key=lambda x: int(x, 16))
    ew = sorted(set(re.findall(r'\b(?:ew|ew0|ew2|ewram)\s*\+\s*(0x[0-9A-Fa-f]{2,5})', body)), key=lambda x: int(x, 16))
    sets = sorted(set(re.findall(r'window\.(__\w+)\s*=(?!=)', body)))
    uses = sorted(set(re.findall(r'window\.(__\w+)', body)) - set(sets))
    ids = sorted(set(re.findall(r'(?:getElementById\(|\$\()"(\w+)"\)', body)))
    return rom, iw, ew, sets, uses, ids

os.makedirs(out, exist_ok=True)
for f in os.listdir(out):
    if re.match(r'\d{3}-', f): os.remove(os.path.join(out, f))
rows = []
for n, (nm, kind, a, b, what) in enumerate(pieces):
    label = nm or name_of(a, b)
    # the module's own first comment (within its first 25 lines), else its name
    own = next((L[k].strip().lstrip('/').strip() for k in range(a, min(b, a + 25)) if L[k].strip().startswith('//') and len(L[k].strip()) > 6), None)
    feat = what or own or label
    fn = '%03d-%s.%s' % (n, slug(label), kind)
    rom, iw, ew, sets, uses, ids = touches(a, b)
    pre = '//@ ' if kind == 'js' else '<!--@ '
    post = '' if kind == 'js' else ' -->'
    def h(k, v): return pre + k + ': ' + v + post
    head = [h('module', fn), h('feature', feat[:160]), h('from', '%s page lines %d-%d' % (ver, a + 1, b))]
    if rom: head.append(h('rom writes', ' '.join(rom[:60]) + (' ...' if len(rom) > 60 else '')))
    if iw: head.append(h('iwram', ' '.join(iw[:60]) + (' ...' if len(iw) > 60 else '')))
    if ew: head.append(h('ewram', ' '.join(ew[:60]) + (' ...' if len(ew) > 60 else '')))
    if sets: head.append(h('sets', ' '.join(sets)))
    if uses: head.append(h('reads', ' '.join(uses[:40]) + (' ...' if len(uses) > 40 else '')))
    if ids: head.append(h('elements', ' '.join(ids[:30])))
    body = '\n'.join(L[a:b])
    with open(os.path.join(out, fn), 'w', encoding='utf8', newline='') as f:
        f.write('\n'.join(head) + '\n' + body + ('\n' if n < len(pieces) - 1 else ''))
    rows.append((fn, b - a, feat, rom, iw, ew, sets))
with open(os.path.join(out, 'MODULES.md'), 'w', encoding='utf8') as f:
    f.write('# Play Room page modules (%s)\n\nBuilt by `python3 tools/page/build.py %s OUT.html`; made by tools/page/split.py. '
            'Lines = page lines. ROM = ROM offsets the module writes; RAM = game IWRAM/EWRAM offsets it touches.\n\n'
            '| module | lines | feature | ROM | RAM |\n|---|---|---|---|---|\n' % (ver, out))
    for fn, nlines, feat, rom, iw, ew, sets in rows:
        f.write('| %s | %d | %s | %s | %s |\n' % (fn, nlines, feat.replace('|', '/')[:90], len(rom) or '', ('%d iw, %d ew' % (len(iw), len(ew))) if (iw or ew) else ''))
print(len(pieces), 'modules ->', out)
