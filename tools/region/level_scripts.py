"""Merged levels keep their scripts in a region (2026-12-05; docs/level-scripts.md).

A joined region is one level slot, so every merged level's object groups, scripts and patrol paths go into the base
level's object data, and every reference to them is renumbered: the (group, script) pairs that triggers, enemies,
ground items and script commands run, the objects script commands act on, path numbers, level-local variables, and
the coordinates inside records, paths and commands (moved with the level's block).

Each merged level starts when a hero first walks onto it: a ring of trigger zones (record type 5) along its block's
walkable border, and one at every region entry point inside it, run the level's own start (its part-0 group and
script, its first group and start script) and switch the level's other zones off. So a level's enemies and scripted
fights appear as in the original game when you arrive, and the game's 256-object pool is not filled at load.

Runtime numbering (what the bytes in records and commands mean): group 0 = part 0's group, group g = the hero part's
group g-1; script 0 = part 0's script, script s = the hero part's script s-1. (group, script) 0 means none, and 1 means
none too once the level started (the game runs group 1 / script 1 itself at load).
"""
import struct

# script commands: op -> [(kind, byte offset in the command)]; kinds: obj (group, item), gs (group, script),
# group, path, xy (u16 x, u16 y), var (level variable 0-2), level (a level change; [4] = level)
OPS = {
    1: [('obj', 4)], 2: [('obj', 4)], 3: [('obj', 4)], 4: [('obj', 4)], 5: [('gs', 6)], 12: [('gs', 6)],
    13: [('obj', 4)], 16: [('obj', 4)], 18: [('obj', 4), ('gs', 6)], 19: [('level', 4)], 21: [('gs', 8)],
    28: [('level', 4)], 30: [('obj', 4), ('obj', 6)], 31: [('obj', 4), ('gs', 6), ('path', 8)],
    24: [('xy', 4)], 32: [('xy', 4), ('obj', 8)], 33: [('xy', 4), ('obj', 8), ('gs', 10)], 34: [('obj', 4), ('path', 10)],
    35: [('obj', 4)], 36: [('obj', 4)], 37: [('obj', 4)], 38: [('obj', 4)], 39: [('obj', 4)], 41: [('obj', 4)], 42: [('obj', 4)], 43: [('obj', 4)],
    48: [('group', 4)], 49: [('group', 4)], 50: [('group', 4)], 51: [('group', 4)],
    53: [('obj', 4)],   # (Pelennor 2026-12-10) 19 uses, mostly boss levels (98 Witch King, 53, 49, 58): bytes 4-5 (group, item), 6-7 ff ff; in 98 it names the 0x23 and 0x28 (boss) records
    27: [('obj', 4)],   # (Anduin 2026-12-11) 2 uses (0 part 2 script 5, 2 part 1 script 16): 8 bytes 00 ff nn ff: (group 0, item ff) = the players, then a value (100 / 1)
    14: [('obj', 4)],   # (Moria 2026-12-12) 2 uses, both in 83 Long Stairs part 1 (scripts 22, 24): 8 bytes 07 03 / 07 08 ff ff, (group, item) like 53/60
    40: [('obj', 4)],   # (Morgul 2026-12-12) 1 use (76 Crossroads part 1 script 0): 8 bytes 01 0c ff ff, (group, item) like 53/60
    60: [('obj', 4)],   # (Minas Tirith 2026-12-11) 6 uses, all in 69 Gates (scripts 10, 11, 14 of parts 1 and 2): 8 bytes, 4-5 = 00 01, 6-7 ff ff, the same shape as 53: (group, item)
    52: [('gs', 7), ('gs', 9)], 57: [('gs', 7), ('gs', 9)], 55: [('xy', 4), ('obj', 8), ('gs', 10)], 62: [('var', 4), ('gs', 7), ('gs', 9)], 63: [('var', 4)], 68: [('gs', 4), ('gs', 6)],
}
SAFE_OPS = {0, 6, 7, 8, 9, 10, 15, 22, 25, 26, 45, 46, 54, 58, 59, 67}   # no references (sounds, music, globals, HUD; 46 ends the chapter;
# Pelennor 2026-12-10: 54 has no arguments (4 bytes; the Witch King's fight); Dunharrow 2026-12-05: 58 sets and 59 adds to a counter at 0x03003238 + [4], 67 plays a sound [4])
# 0x2B (Paths of the Dead 2026-12-12): 4 in the game (25, 85, 86): x, y, a kind at byte 8 (3/4/6), bytes 9-10 always 0. 0x2E: 50, only in 85
# and 88: rows of points (the Chasm's lip by its east door, the Vapors' ledges), bytes 8-11 the same along a row (00 04 00 00 in both
# levels, 01 06 00 1c, 00 00 15 17): settings, read as no references
# Cirith Ungol 2026-12-12: 10 has one byte at [4] (20-125, steps of 5; 6, 115-117 only), no references
# op 26 makes the level's screen effect object (0x0801CCE0(2), kept at 0x03003BB0); its pictures go into the tile
# slots the region's ground uses (black squares on the ground at Edoras Fields), so a merged level's is left out
MERGED_DROP = {26}
# records: type -> [(kind, byte offset)]; 's' = a script number alone (its group is 0)
RECS = {
    0x02: [('gs', 16), ('path', 11)], 0x03: [('s', 12)], 0x04: [('gs', 14), ('gs', 16), ('path', 8)], 0x05: [('gs', 13)],
    0x06: [('gs', 14)], 0x07: [('gs', 10)], 0x0A: [('gs', 9)], 0x0B: [('gs', 11)], 0x0C: [('gs', 12)], 0x0D: [('gs', 9)],
    0x0E: [('gs', 14)], 0x0F: [('gs', 16), ('xy', 8)], 0x10: [('gs', 14)], 0x12: [('gs', 8)], 0x13: [('gs', 8)],
    0x14: [('gs', 10)], 0x15: [('gs', 10)], 0x16: [('gs', 10)], 0x17: [('gs', 10)], 0x19: [('gs', 10)],
    0x1A: [('gs', 10)], 0x1D: [('gs', 10)], 0x21: [('gs', 10)], 0x22: [('gs', 10)], 0x25: [('gs', 9)],
    0x1C: [('gs', 10)], 0x20: [('gs', 10)],   # (Anorien 2026-12-07) the beacons' 12-byte records: x, y, two params, then (group, script) like 0x1D/0x21 (0x20's script 29 in West Beacon)
    0x18: [('gs', 9)],  # (Mindolluin 2026-12-10) in 58, 121, 99, 105: bytes 8-11 00, g?, s?, ff (byte 10 0x37/0x36/0x0B/0x06/0); read as (group, script) at 9, a guess; 105's is all zero
    0x2A: [('xy', 8), ('gs', 16)],   # (Pelennor camps 2026-12-11) 20-byte records in 99 (3) and 106 (7): x, y, a second point at 8 (its target), a kind at 12, then (group, script) at 16 (99: scripts 10, 12, 11 of its 14; 106: 0)
    0x26: [('gs', 9)],  # (Orthanc 2026-12-23) the boss in 53 and 55: x, y, a kind 4 at byte 8, then (group, script) at 9 as 0x28: the script his defeat runs (53 part 1: 14, part 2: 2; 55: 0 0). Read as no references before, so the region ran its own script 14 and his defeat ended nothing
    0x28: [('gs', 9)],  # (Pelennor 2026-12-10) only in 98 Witch King (the boss): bytes 8-11 04 05 0d ff = kind 4, group 5 (the exit door's group), script 13 (the level's last), so (group, script) at 9
    0x1E: [('gs', 10)],  # (Anduin 2026-12-11) 12-byte records, 77 in the game (0, 2, 3, 14, 24, ...): x, y, then bytes 8-11; bytes 10-11 are 0 or a (group, script) in range (0: 6/29 of 56, 2: 0/9 of 23, 14: 3/3 and 0/3 of 4), as in 0x1D
    0x1B: [('gs', 9)],  # (Gorgoroth 2026-12-12) 99 in the game (16, 18, 27, 29, 42, 81, 84-88, 115-117): x, y, a kind at byte 8, bytes 9-10 0 0 or a (group, script) in range (18: 15/27, 16/28 of 31; 84: 0/39 of 39), as 0x24
    0x30: [('gs', 9)],  # (Mount Doom 2026-12-12) 10 in the game (27, 58): x, y, a kind 1 at byte 8, bytes 9-10 0 0 (27) or 4/5 0 (58: a group in range, as 0x1B)
    0x1F: [('gs', 9)],  # (Paths of the Dead 2026-12-12) 133 in the game, only in 85-88: x, y, a kind at byte 8 (2-7), bytes 9-10 0 0, a group in range (87: 6-19 of 21) or a script (88: 6, 10, 17), as 0x1B
    0x24: [('gs', 9)],  # (Cirith Ungol 2026-12-12) 6 in the game (6, 116, 117): x, y, a kind at byte 8, bytes 9-10 0 0 or a (group, script) in range (6 part 2: 2, 18 of 18), as in 0x25
    0x23: [('s', 9)],   # (Mindolluin 2026-12-10) 4 in the game (92, 72, 98, 105): bytes 8-11 n, ?, 00, ff; byte 9 is 0 except 7 in 98, read as a script (a guess; 105's is 0, so nothing changes there)
}
SAFE_RECS = {0x01, 0x08, 0x11, 0x2F, 0x2B, 0x2E, 0x2D}   # 0x2D (Orthanc 2026-12-23): Saruman's 14 purple stones in the hall (53), 8-byte records, x and y only. 0x2F (Pelennor 2026-12-10): 10 in the game (25, 92, 93, 99): x, y, a kind at byte 8 (1/4/6/7), bytes 9-10 always 0: no references
NOOP = struct.pack('<I4B', 68, 0, 0, 0, 0)       # op 68 with (0, 0) both ways: runs nothing (same length as 19 / 28)
OFF_MAP = (8, 8)                                  # where a record that must go (a door into a walked level) is put


def oplen(rom, op):
    return rom[0x58210 + op]


def parse_scripts(rom, sec):
    n = struct.unpack('<H', sec[:2])[0]
    offs = struct.unpack('<%dH' % n, sec[2:2 + 2 * n])
    out = []
    for i, o in enumerate(offs):
        end = offs[i + 1] if i + 1 < n else len(sec)
        cmds, p = [], o
        while p < end:
            op = struct.unpack('<I', sec[p:p + 4])[0]
            l = oplen(rom, op) if op < 0x48 else 0
            assert l, ('bad script op', op)
            cmds.append(bytearray(sec[p:p + l])); p += l
            if op == 0: break
        out.append(cmds)
    return out


def build_scripts(scripts):
    n = len(scripts); assert n <= 256, ('too many scripts', n)
    head = 2 + 2 * n; head += -head % 4
    body, offs = bytearray(), []
    for s in scripts:
        offs.append(head + len(body))
        for c in s: body += c
    return struct.pack('<H', n) + struct.pack('<%dH' % n, *offs) + bytes(head - 2 - 2 * n) + bytes(body)


def parse_paths(sec):
    n = struct.unpack('<H', sec[:2])[0]
    offs = struct.unpack('<%dH' % n, sec[2:2 + 2 * n])
    out = []
    for o in offs:
        k = struct.unpack('<I', sec[o:o + 4])[0]
        out.append([bytearray(sec[o + 4 + 8 * j:o + 12 + 8 * j]) for j in range(k)])
    return out


def build_paths(paths):
    n = len(paths); assert n <= 256, ('too many paths', n)
    head = 2 + 2 * n; head += -head % 4
    body, offs = bytearray(), []
    for p in paths:
        offs.append(head + len(body)); body += struct.pack('<I', len(p)) + b''.join(bytes(q) for q in p)
    return struct.pack('<H', n) + struct.pack('<%dH' % n, *offs) + bytes(head - 2 - 2 * n) + bytes(body)


class Renumber:
    """one level's references -> the region's"""
    def __init__(self, gmap, smap, pmap, vmap, dx, dy, walked, drop=()):
        self.drop = set(drop)
        self.gmap, self.smap, self.pmap, self.vmap, self.dx, self.dy, self.walked = gmap, smap, pmap, vmap, dx, dy, walked

    def gs(self, b, o):
        g, s = b[o], b[o + 1]
        if g > 1: b[o] = self.gmap[g]           # 0 and 1 mean none (1: the level's own first group, already live)
        if s > 1: b[o + 1] = self.smap[s]

    def obj(self, b, o):
        g, i = b[o], b[o + 1]
        if g == 0 and i >= 0xFE: return         # the players
        b[o] = self.gmap[g]

    def identity(self):
        same = lambda m: all(k == v for k, v in (m.items() if hasattr(m, 'items') else enumerate(m)))
        return self.dx == 0 and self.dy == 0 and same(self.gmap) and same(self.smap) and same(self.pmap)

    def xy(self, b, o):
        x, y = struct.unpack('<HH', b[o:o + 4])
        struct.pack_into('<HH', b, o, x + self.dx, y + self.dy)

    def record(self, it):
        it = bytearray(it)
        t = it[0]
        if t not in RECS:
            # (citadel 2026-12-24) a record whose references aren't known passes unchanged when nothing is renumbered
            # or moved: a level alone in its region at the origin (Denethor Fall's and the Steward's Tomb's 0x27)
            assert t in SAFE_RECS or self.identity(), ('record type with unknown references: 0x%02X' % t)
            return it
        for kind, o in RECS[t]:
            if o >= len(it): continue
            if kind == 'gs': self.gs(it, o)
            elif kind == 's':
                if it[o] > 1: it[o] = self.smap[it[o]]
            elif kind == 'path': it[o] = self.pmap.get(it[o], it[o])
            elif kind == 'xy': self.xy(it, o)
        return it

    def command(self, c):
        op = struct.unpack('<I', c[:4])[0]
        if op in self.drop:
            assert len(c) == len(NOOP), ('dropped op of another length', op)
            c[:] = NOOP; return c
        if op in SAFE_OPS: return c
        assert op in OPS, ('script op with unknown references: %d' % op)
        for kind, o in OPS[op]:
            if kind == 'gs': self.gs(c, o)
            elif kind == 'obj': self.obj(c, o)
            elif kind == 'group':
                if c[o] > 1: c[o] = self.gmap[c[o]]
            elif kind == 'path': c[o] = self.pmap.get(c[o], c[o])
            elif kind == 'xy': self.xy(c, o)
            elif kind == 'var': c[o] = self.vmap[c[o]]
            elif kind == 'level':
                if c[o] in self.walked:         # a level change into a level now walked to on the region's ground
                    assert len(c) == len(NOOP), ('level change op of another length', op)
                    c[:] = NOOP
        return c


def script_refs(b, table, key):
    """the script numbers a record (table RECS, key = type) or a command (OPS, key = op) runs"""
    out = []
    for kind, o in table.get(key, []):
        if o + 1 >= len(b) + (kind == 's'): continue
        if kind == 'gs': out.append(b[o + 1])
        elif kind == 's': out.append(b[o])
    return out


def reachable(records, scripts, roots):
    """runtime script numbers any record or reachable script can run, from roots (the level's start scripts); the
    rest never run and are left out of the region (Rohan's levels together come close to the 256-script limit)"""
    seen = set(roots)
    for it in records: seen.update(script_refs(it, RECS, it[0]))
    todo = list(seen)
    while todo:
        s = todo.pop()
        if s >= len(scripts): continue
        for c in scripts[s]:
            for t in script_refs(c, OPS, struct.unpack('<I', c[:4])[0]):
                if t not in seen: seen.add(t); todo.append(t)
    return sorted(s for s in seen if s < len(scripts))


def group_refs(b, table, key):
    """the group numbers a record or command names (spawns, switches, objects in it)"""
    out = []
    for kind, o in table.get(key, []):
        if kind in ('gs', 'obj', 'group') and o < len(b): out.append(b[o])
    return out


def used_groups(records, scripts):
    """runtime groups anything can name; the rest can never be spawned and are left out"""
    seen = {0, 1}
    for it in records: seen.update(group_refs(it, RECS, it[0]))
    for s in scripts:
        for c in s: seen.update(group_refs(c, OPS, struct.unpack('<I', c[:4])[0]))
    return seen
