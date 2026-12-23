# Per-level parts survey (2026-12-22): which part each story variant gets, every group's records, every script.
#   python3 tools/story/parts.py ROM LEVEL [LEVEL...]   (variant n = the sub table's [1 + n]; labelled with hero n's name)
import sys, struct, json
from collections import Counter
import os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H_, '..', 'siege')); sys.path.insert(0, os.path.join(H_, '..', 'region'))
from romlib import Rom, OBJECTS, LEVELS
from spawns import parse_groups
import level_scripts as LS
R = Rom(sys.argv[1]); rom = R.rom
HERO = ['Frodo', 'Legolas', 'Aragorn', 'Gandalf', 'Eowyn', 'Gimli', 'Sam', 'Smeagol']
for L in [int(x) for x in sys.argv[2:]]:
    blob = R.u32(OBJECTS + 12 * L + 4); b = rom[blob - 0x08000000:]; sub, n = struct.unpack('<HH', b[:4])
    np_ = b[sub]; hp = list(b[sub + 1:sub + 9])
    e = R.entry(L)
    print('=== level', L, 'parts', np_, 'hero->part', dict(zip(HERO, hp)), 'entry words', [hex(x) for x in e[:8]])
    for k in range(np_):
        off = struct.unpack('<H', b[sub + 0xC + 8 * k:][:2])[0]
        d = bytes(R.decomp(blob + off)); op, osc, cnt, ot = struct.unpack('<HHHH', d[:8])
        who = [HERO[h] for h in range(8) if hp[h] == k]
        try: groups = parse_groups(d[op if False else 8:])
        except Exception as ex: print(' part', k, 'bad', ex); continue
        print(' part %d (%s) len %d' % (k, ','.join(who) or ('all' if k == 0 else '-'), len(d)))
        for gi, g in enumerate(groups):
            c = Counter(); ex = []
            for it in g['items']:
                t = it[0]; c[t] += 1
                if t in (0x0B, 0x16, 0x19, 0x1A, 0x26, 0x2D, 0x10, 0x07, 0x0A, 0x03, 0x11, 0x0F, 0x0D, 0x14, 0x05):
                    x, y = struct.unpack('<HH', it[4:8]); ex.append('%02x@%d,%d:%s' % (t, x, y, it[8:].hex()))
            print('   g%d %s' % (gi, dict((hex(k2), v) for k2, v in c.items())))
            for s in ex[:40]: print('      ', s)
        # scripts
        try:
            sc = LS.parse_scripts(rom, d[osc:ot] if ot > osc else b'')
        except Exception as ex2:
            sc = None; print('   scripts: parse failed', ex2)
        if sc:
            for si, s in enumerate(sc):
                print('   script %d: %s' % (si, ' '.join('%d:%s' % (c_[0], c_[1].hex()) if isinstance(c_, tuple) else str(c_) for c_ in s)[:400]))
