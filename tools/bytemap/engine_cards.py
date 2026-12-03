#!/usr/bin/env python3
"""Card checks, engine side (Phase 1.5, 2026-12-03): which game code writes each 64-byte card of game memory.

    python3 tools/bytemap/engine_cards.py BYTEMAP.json DUMP.json [DUMP2.json ...] [--out report.json]

DUMP.json = probe result of tools/test/region-walk.js on a test engine built with ROTK_CARDS
(PASSES=1 INJ=tools/bytemap/engine-on.js PROBE=tools/bytemap/engine-dump.js); BYTEMAP.json = tools/bytemap/rom-writes.js
on the same site. A writer PC inside ROM bytes the byte map gives to a feature is that feature's hook code; other ROM
PCs are the game's own code; 0x03xxxxxx PCs are code the game copied to IWRAM; 0xD... are DMA channels.

Fails (exit 1) when the game's own code or a DMA writes the mod's RAM area (EWRAM 0x0203F000-0x0203FFFF, where the hooks
and the page keep their state), unless engine-allow.json lists that range with a reason.
"""
import base64, json, os, struct, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
out_path = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None
if out_path in args: args.remove(out_path)
bm, dumps = json.load(open(args[0])), args[1:]
rng = sorted((int(r['start'], 16), int(r['end'], 16), r['owner']) for r in bm['ranges'])
import bisect
starts = [r[0] for r in rng]
def who(pc):
    if pc >> 28 == 0xD: return 'DMA ' + ('ch%d' % ((pc & 0xF) - 1) if pc & 0xF0 == 0 else 'timed mode %d' % (pc & 0xF))
    if pc == 0: return 'unknown (no store marked yet)'
    interp = ' (interpreter)' if pc & 1 else ''
    pc &= ~1
    if pc >> 24 in (8, 9):
        off = pc - 0x08000000 if pc >> 24 == 8 else pc - 0x08000000
        i = bisect.bisect_right(starts, off) - 1
        if i >= 0 and rng[i][0] <= off < rng[i][1]: return 'hook: ' + rng[i][2] + interp
        return 'game code' + interp
    if pc < 0x4000: return 'BIOS (a SWI call)'
    if pc >> 24 == 3: return 'game code in IWRAM' + interp
    if pc >> 24 == 2: return 'code in EWRAM' + interp
    return 'pc %08x' % pc + interp

REG = [('ewram', 0x02000000, 4096), ('iwram', 0x03000000, 512), ('pal', 0x05000000, 16), ('vram', 0x06000000, 1536), ('oam', 0x07000000, 16), ('dev', 0, 1024)]
def card_addr(c):
    for name, base, n in REG:
        if c < n: return name, (base + c * 64) if base else c * 64
        c -= n
allow, allow_pc = [], {}
ap = os.path.join(HERE, 'engine-allow.json')
if os.path.exists(ap):
    for a in json.load(open(ap))['allow']:
        if 'pc' in a: allow_pc[int(a['pc'], 16)] = a['why']; continue   # this writer may write the mod area
        x, y = (int(v, 16) for v in a['at'].split('-')); allow.append((x, y, a['why']))

cards = defaultdict(lambda: defaultdict(int)); pcs = defaultdict(lambda: defaultdict(int)); dropped = 0
for dp in dumps:
    d = json.load(open(dp))
    for g in d['games']:
        t = base64.b64decode(g['b64']); dropped += g['dropped']
        for c in range(len(t) // 32):
            for k in range(4):
                pc, n = struct.unpack_from('<II', t, c * 32 + k * 8)
                if n: cards[c][who(pc)] += n; pcs[c][pc] += n
rows, bad = [], []
for c in sorted(cards):
    reg, addr = card_addr(c)
    w = dict(cards[c]); row = {'card': '%s:%08x' % (reg, addr), 'writers': w, 'pcs': {'%08x' % k: v for k, v in pcs[c].items()}}
    mod = reg == 'ewram' and 0x0203F000 <= addr < 0x02040000
    why = next((y for a0, a1, y in allow if a0 <= addr < a1), None)
    foreign = [pc for pc in pcs[c] if who(pc).startswith(('game code', 'DMA', 'code in')) and pc not in allow_pc]
    if mod and not foreign and any(pc in allow_pc for pc in pcs[c]): row['allowed'] = '; '.join(sorted({allow_pc[pc] for pc in pcs[c] if pc in allow_pc}))
    if mod and foreign:
        row['problem'] = "game code or DMA writes the mod's RAM area"
        if why: row['allowed'] = why
        else: bad.append(row)
    rows.append(row)
hooks_into_game = [r for r in rows if not r['card'].startswith('ewram:0203f') and any(k.startswith('hook') for k in r['writers'])]
for r in rows:
    if 'problem' in r or r['card'].startswith('ewram:0203f'):
        print('FAIL' if r in bad else ('ok* ' if 'allowed' in r else 'ok  '), r['card'], '|', '; '.join('%s x%d' % kv for kv in r['writers'].items())[:150])
print('%d cards written, %d in the mod RAM area, %d game cards written by hook code, %d writes over 4 writers per card' %
      (len(rows), sum(1 for r in rows if r['card'].startswith('ewram:0203f')), len(hooks_into_game), dropped))
print('%d problem(s)' % len(bad))
if out_path: json.dump({'cards': rows, 'problems': len(bad), 'dropped': dropped}, open(out_path, 'w'), indent=1)
sys.exit(1 if bad else 0)
