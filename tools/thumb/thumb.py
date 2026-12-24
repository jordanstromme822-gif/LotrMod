#!/usr/bin/env python3
"""A small Thumb-1 (ARMv4T) decoder for reading the game's code without outside tools (2026-12-23).

    python3 tools/thumb/thumb.py ROM ADDR [COUNT]        disassemble COUNT halfwords from ADDR (hex)
    python3 tools/thumb/thumb.py ROM --calls TARGET      every BL in the ROM that calls TARGET (hex)

As a module: dis(rom, addr, n) -> [(addr, text, info)], bl_target(rom, addr) and calls_to(rom, target).
Covers the 19 Thumb formats; literal loads show the word they load. Addresses are GBA addresses (0x08xxxxxx).
"""
import struct, sys

R = ['r0', 'r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7', 'r8', 'r9', 'r10', 'r11', 'r12', 'sp', 'lr', 'pc']
CC = ['eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 'hi', 'ls', 'ge', 'lt', 'gt', 'le', 'al', '??']
ALU = ['and', 'eor', 'lsl', 'lsr', 'asr', 'adc', 'sbc', 'ror', 'tst', 'neg', 'cmp', 'cmn', 'orr', 'mul', 'bic', 'mvn']


def h16(rom, a): return struct.unpack('<H', rom[a - 0x08000000:a - 0x08000000 + 2])[0]
def w32(rom, a): return struct.unpack('<I', rom[a - 0x08000000:a - 0x08000000 + 4])[0]
def rl(m): return '{' + ','.join(R[i] for i in range(8) if m >> i & 1)


def one(rom, a):
    """-> (text, size, info) for the instruction at a"""
    i = h16(rom, a); info = {}
    if i >> 13 == 0 and (i >> 11) & 3 != 3:
        op = ['lsl', 'lsr', 'asr'][(i >> 11) & 3]; return '%s %s,%s,#%d' % (op, R[i & 7], R[i >> 3 & 7], i >> 6 & 31), 2, info
    if i >> 11 == 3:
        op = 'sub' if i >> 9 & 1 else 'add'; v = (i >> 6) & 7
        return ('%s %s,%s,#%d' if i >> 10 & 1 else '%s %s,%s,%s') % (op, R[i & 7], R[i >> 3 & 7], v if i >> 10 & 1 else R[v]), 2, info
    if i >> 13 == 1:
        return '%s %s,#0x%x' % (['mov', 'cmp', 'add', 'sub'][i >> 11 & 3], R[i >> 8 & 7], i & 255), 2, info
    if i >> 10 == 0x10:
        return '%s %s,%s' % (ALU[i >> 6 & 15], R[i & 7], R[i >> 3 & 7]), 2, info
    if i >> 10 == 0x11:
        op = i >> 8 & 3; d = (i & 7) | (i >> 4 & 8); s = i >> 3 & 15
        if op == 3: return ('blx %s' if i >> 7 & 1 else 'bx %s') % R[s], 2, info
        return '%s %s,%s' % (['add', 'cmp', 'mov'][op], R[d], R[s]), 2, info
    if i >> 11 == 9:
        la = ((a + 4) & ~3) + (i & 255) * 4; v = w32(rom, la); info['lit'] = v
        return 'ldr %s,=0x%08x' % (R[i >> 8 & 7], v), 2, info
    if i >> 12 == 5:
        if i >> 9 & 1 == 0: op = ['str', 'strb', 'ldr', 'ldrb'][i >> 10 & 3]
        else: op = ['strh', 'ldsb', 'ldrh', 'ldsh'][i >> 10 & 3]
        return '%s %s,[%s,%s]' % (op, R[i & 7], R[i >> 3 & 7], R[i >> 6 & 7]), 2, info
    if i >> 13 == 3:
        b = i >> 12 & 1; l = i >> 11 & 1; off = (i >> 6 & 31) * (1 if b else 4)
        return '%s %s,[%s,#0x%x]' % (['str', 'ldr', 'strb', 'ldrb'][b * 2 + l], R[i & 7], R[i >> 3 & 7], off), 2, info
    if i >> 12 == 8:
        return '%s %s,[%s,#0x%x]' % ('ldrh' if i >> 11 & 1 else 'strh', R[i & 7], R[i >> 3 & 7], (i >> 6 & 31) * 2), 2, info
    if i >> 12 == 9:
        return '%s %s,[sp,#0x%x]' % ('ldr' if i >> 11 & 1 else 'str', R[i >> 8 & 7], (i & 255) * 4), 2, info
    if i >> 12 == 10:
        return 'add %s,%s,#0x%x' % (R[i >> 8 & 7], 'sp' if i >> 11 & 1 else 'pc', (i & 255) * 4), 2, info
    if i >> 8 == 0xB0:
        return '%s sp,#0x%x' % ('sub' if i >> 7 & 1 else 'add', (i & 127) * 4), 2, info
    if i >> 12 == 11 and (i >> 9 & 3) == 2:
        l = i >> 11 & 1; rb = i >> 8 & 1
        extra = (',pc' if l else ',lr') if rb else ''
        return '%s %s%s}' % ('pop' if l else 'push', rl(i & 255), extra), 2, info
    if i >> 12 == 12:
        return '%s %s!,%s}' % ('ldmia' if i >> 11 & 1 else 'stmia', R[i >> 8 & 7], rl(i & 255)), 2, info
    if i >> 12 == 13:
        c = i >> 8 & 15
        if c == 15: return 'swi 0x%x' % (i & 255), 2, info
        off = (i & 255) - (256 if i & 128 else 0); t = a + 4 + off * 2; info['to'] = t
        return 'b%s 0x%08x' % (CC[c], t), 2, info
    if i >> 11 == 0x1C:
        off = (i & 0x7FF) - (0x800 if i & 0x400 else 0); t = a + 4 + off * 2; info['to'] = t
        return 'b 0x%08x' % t, 2, info
    if i >> 11 == 0x1E:
        j = h16(rom, a + 2)
        if j >> 11 == 0x1F:
            hi = (i & 0x7FF) - (0x800 if i & 0x400 else 0); t = a + 4 + (hi << 12) + ((j & 0x7FF) << 1); info['call'] = t
            return 'bl 0x%08x' % t, 4, info
    return '.hword 0x%04x' % i, 2, info


def dis(rom, a, n):
    out = []
    for _ in range(n):
        t, s, info = one(rom, a); out.append((a, t, info)); a += s
    return out


def calls_to(rom, target):
    hits = []
    for a in range(0x08000000, 0x08000000 + len(rom) - 4, 2):
        i = h16(rom, a)
        if i >> 11 == 0x1E and h16(rom, a + 2) >> 11 == 0x1F:
            t, s, info = one(rom, a)
            if info.get('call') == target: hits.append(a)
    return hits


if __name__ == '__main__':
    rom = open(sys.argv[1], 'rb').read()
    if sys.argv[2] == '--calls':
        for a in calls_to(rom, int(sys.argv[3], 16)): print('0x%08x' % a)
    else:
        for a, t, _ in dis(rom, int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40): print('%08x  %s' % (a, t))
