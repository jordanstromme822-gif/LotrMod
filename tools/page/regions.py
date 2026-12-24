#!/usr/bin/env python3
"""Put built regions into the page modules (v296, 2026-12-04).

    python3 tools/page/regions.py MODULE_DIR PACK_DIR [PACK_DIR ...] --v V

For each tools/region/pack.py output (region.bin, tables.bin, region.json): the slot's level and object table entries
(the g.set(hexBytes(...), 0xADDR) lines in the buildgame module, added after the last region's if missing) and the
region file's size and ?v= in the region loader (043-regionsjs.html, maps/x/R<slot>data.wasm). Copy the region.bin
files to the site as maps/x/R<slot>data.wasm yourself.

v336, slot sharing (region.json 'shared', pack.py): a region that shares its slot keeps its level and object records in
its 043 line ('tab', with its arrival 'entries') for the page to write when the game heads into it; 007 keeps the
slot's first region's records only (written if the slot has none yet; the page writes the picked region's anyway). Its file is maps/x/<region.json file>data.wasm.
"""
import json, os, re, struct, sys
d = sys.argv[1]; V = sys.argv[sys.argv.index('--v') + 1]
packs = [a for a in sys.argv[2:] if not a.startswith('--') and a != V]
bg = os.path.join(d, '007-buildgame.js'); rj = os.path.join(d, '043-regionsjs.html')
B = open(bg, encoding='utf-8', newline='').read(); J = open(rj, encoding='utf-8', newline='').read()
for p in packs:
    info = json.load(open(os.path.join(p, 'region.json'))); t = open(os.path.join(p, 'tables.bin'), 'rb').read()
    size = os.path.getsize(os.path.join(p, 'region.bin')); slot = info['slot']
    recs = []                                  # one 0x60-byte record per slot that loads the region (pack 'aliases', v300)
    for k in range(0, len(t), 0x60):
        r = t[k:k + 0x60]; recs += [(struct.unpack('<I', r[:4])[0], r[4:0x50]), (struct.unpack('<I', r[0x50:0x54])[0], r[0x54:0x60])]
    fname = info.get('file', 'R%d' % slot)
    if info.get('shared'):
        tab = ', '.join('[0x%X, "%s"]' % (at, b.hex()) for at, b in recs)
        pat = r'(file: "maps/x/%sdata\.wasm\?v=\d+", at: 0x%X, size: \d+)(, entries: \[[^\]]*\], tab: \[.*?\]\])?' % (fname, info['base'])
        assert len(re.findall(pat, J)) == 1, ('region line', fname)
        J = re.sub(pat, lambda m: m.group(1) + ', entries: %s, tab: [%s]' % (json.dumps(info['own_entries']), tab), J)
    for at, b in recs:
        if info.get('shared') and re.search(r'g\.set\(hexBytes\("[0-9a-f]+"\), 0x%X\);' % at, B): continue   # the slot's first region keeps 007's
        pat = r'g\.set\(hexBytes\("[0-9a-f]+"\), 0x%X\);' % at
        n = len(re.findall(pat, B)); assert n <= 1, ('table line for 0x%X: %d' % (at, n))
        line = 'g.set(hexBytes("%s"), 0x%X);' % (b.hex(), at)
        if n: B = re.sub(pat, line, B)
        else:                                  # a new slot: its lines go after the last region's, before the game is kept
            end = '        game = g; }'; assert B.count(end) == 1
            B = B.replace(end, '        ' + line + '\n' + end)
    pat = r'file: "maps/x/%sdata\.wasm\?v=\d+", at: 0x%X, size: \d+' % (fname, info['base'])
    assert len(re.findall(pat, J)) == 1, ('region line', fname)
    J = re.sub(pat, 'file: "maps/x/%sdata.wasm?v=%s", at: 0x%X, size: %d' % (fname, V, info['base'], size), J)
    assert info['base'] + size <= 0x2000000
    print('slot', slot, 'at 0x%X' % info['base'], 'size', size, 'end 0x%X' % (info['base'] + size))
open(bg, 'w', encoding='utf-8', newline='').write(B); open(rj, 'w', encoding='utf-8', newline='').write(J)
