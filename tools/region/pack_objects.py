"""Objects of a region made of several whole levels (Fangorn, 2026-12-04), for tools/region/pack.py.

PACK.json (pack.py's config) for such a region:
  "levels": [{"level": 37, "block": "Clearing"}, {"level": 38, "block": "Copse"}, ...]
      The first level is the base: its object parts are kept whole (groups, enemy paths, scripts), moved to its block.
      Every other level's records are moved to its block and added to the base's group 0 (always live): all of its
      group 0, and from its later groups (which only that level's scripts switch on) the record types in "keep_types".
  "walked": [38, 39, 36]   doors to these levels are gone (with the 0x12 marker beside each): the levels are now
      walked into on the region's own ground.
  "keep_types": record types kept from the merged levels' later groups (default: enemies 0x0B 0x16 0x1D, wargs
      0x22, vendors 0x11, markers 0x08 0x0C; the scripted waves 0x19 / 0x17 / 0x21 need their own scripts).
  "doors": [[x, y, w, h, level, entry, "note"], ...] region px: new doors (type 3 record, touch box w x h px, each under
      128: the game reads them as signed bytes, a taller box never fires; stack boxes for a wide pass) with the
      game's 0x12 marker beside each, e.g. the door back into the next region.
  "arrivals": [[x, y, id, facing, "note"], ...] region px: new entry points (both players, the second 24 px right), the
      targets of other regions' doors.
  "at": [x, y] px in a level entry: the level's (0, 0) inside its block (Helm's Deep: the Valley inside the Hornburg block).
  "drop_off_land": [types]: records of these types standing where the region has no ground left are dropped.
  "part" in a level entry (not the base): which of its record parts to take (default 1; a level's parts are the heroes'
      variants of it, e.g. Edoras' door out leads to Dunharrow in Eowyn's part and to the Hidden Trail in Gandalf's).
  "campfire_level": the level whose campfire (0x11 record of kind 1) is the region's fireside entry (id 2, as Isengard)
Entries: the base level's own (ids as they are), then the arrivals, then the campfire's (id 2).
"""
import collections, struct


def door_records(P):
    """PACK.json 'doors' (any region): a type 3 record each (touch box from x, y, w x h px) and the game's 0x12 marker
    beside it, for the base's group 0"""
    out = []
    for x, y, w, h, level, entry, *note in P.get('doors', []):
        assert 0 < w < 128 and 0 < h < 128, ('door box must be under 128 px each way (signed bytes)', x, y, w, h)
        out.append(struct.pack('<4sHHBBBBB3s', b'\x03\0\0\0', x, y, w, h, entry, level, 0, b'\xff\xff\xff'))
        out.append(struct.pack('<4sHHHH', b'\x12\0\0\0', x + 2, y - 9, 0, 0xFFFF))
    return out


def arrivals(P, GA, GC):
    """PACK.json 'arrivals' (any region): entry points for both players (the second 24 px right)"""
    walkable = lambda x, y: GA[y // 8][x // 8][0] and not (GC[y // 8][x // 8] & 7) in (1, 2)
    out = []
    for x, y, eid, facing, *note in P.get('arrivals', []):
        for pl in (0, 1):
            assert walkable(x + 24 * pl, y), ('arrival blocked', x + 24 * pl, y)
            out.append(struct.pack('<HHBBBB', x + 24 * pl, y, eid, pl, facing, 0xff))
    return out


def merge_levels(P, R, blocks, obj_parts, split_part, move, build_groups, extra, GA, GC):
    lv = P['levels']; walked = set(P.get('walked', []))
    keep = set(P.get('keep_types', [0x0B, 0x16, 0x1D, 0x22, 0x11, 0x08, 0x0C]))
    off = {e['level']: (blocks[e['block']]['x'] * 32 + e.get('at', [0, 0])[0], blocks[e['block']]['y'] * 32 + e.get('at', [0, 0])[1]) for e in lv}
    # 'drop_off_land': records of these types whose spot is no longer ground (void, or under the mountains' key tile)
    # are left out (Helm's Deep: the Hornburg's torches and orcs in the opened sky and the Valley's cut forest strip)
    dtypes = set(P.get('drop_off_land', []))
    def on_land(it):
        if it[0] not in dtypes: return True
        x, y = pos(it); x //= 8; y //= 8
        if not (0 <= y < len(GA) and 0 <= x < len(GA[0])): return False
        t = GA[y][x][0]; return bool(t) and not isinstance(t, tuple)
    dropped = collections.Counter()
    pos = lambda it: struct.unpack('<HH', it[4:8])

    def doors_gone(items):            # the doors into walked levels and the 0x12 marker next to each (within 64 px)
        d = [pos(it) for it in items if it[0] == 3 and it[0xB] in walked]
        return lambda it: (it[0] == 3 and it[0xB] in walked) or (it[0] == 0x12 and any(abs(pos(it)[0] - x) <= 64 and abs(pos(it)[1] - y) <= 64 for x, y in d))

    # records from the other levels, into the base's group 0
    added, counts = [], {}
    for e in lv[1:]:
        L = e['level']; dx, dy = off[L]
        _, _, parts = obj_parts(L)
        groups = split_part(parts[e.get('part', 1)])[0]   # 'part': which record part (heroes' variant) to take, default 1
        gone = doors_gone([it for g in groups for it in g['items']])
        n = 0
        for gi, g in enumerate(groups):
            for it in g['items']:
                if gone(it): continue
                if gi == 0 or it[0] in keep:
                    m_ = move(it, dx, dy)
                    if on_land(m_): added.append(m_); n += 1
                    else: dropped[m_[0]] += 1
        counts[L] = n
    B = lv[0]['level']; bx, by = off[B]
    bsub, bents, bparts = obj_parts(B)

    def merged(part):
        groups, paths, scripts, tail, cnt = split_part(part)
        gone = doors_gone([it for g in groups for it in g['items']])
        out = [dict(b1=g['b1'], items=[move(it, bx, by) for it in g['items'] if not gone(it)]) for g in groups]
        for g in out:
            keep_ = [it for it in g['items'] if on_land(it)]
            for it in g['items']:
                if not on_land(it): dropped[it[0]] += 1
            g['items'] = keep_
        out[0]['items'] += added + extra
        p = bytearray(8) + build_groups(out)
        o_paths = len(p); p += paths
        o_scripts = len(p); p += scripts
        o_tail = len(p); p += tail
        struct.pack_into('<HHHH', p, 0, o_paths, o_scripts, cnt, o_tail)
        return bytes(p)
    newparts = [bparts[0]] + [merged(p) for p in bparts[1:]]

    def shift(e, dx, dy):
        x, y = struct.unpack('<HH', e[:4]); return struct.pack('<HH', x + dx, y + dy) + e[4:]
    ents = [shift(e, bx, by) for e in bents]
    walkable = lambda x, y: GA[y // 8][x // 8][0] and not (GC[y // 8][x // 8] & 7) in (1, 2)
    ents += arrivals(P, GA, GC)
    FX = FY = None
    if 'campfire_level' in P:
        CL = P['campfire_level']; cx, cy = off[CL]
        fires = [pos(it) for g in split_part(obj_parts(CL)[2][1])[0] for it in g['items'] if it[0] == 0x11 and it[8] == 1]
        assert fires, 'no campfire in level %d' % CL
        FX, FY = fires[0][0] + cx, fires[0][1] + cy
        for pl, (dx, dy) in enumerate([(-20, 55), (20, 58)]):
            x, y = FX + dx, FY + dy
            assert walkable(x, y), ('campfire entry blocked', x, y)
            ents.append(struct.pack('<HHBBBB', x, y, 2, pl, 2, 0xff))
    info = dict(level_px={str(L): list(o) for L, o in off.items()}, merged_records=counts, new_doors=len(P.get('doors', [])),
                **({'dropped_off_land': {hex(k): v for k, v in dropped.items()}} if dtypes else {}))
    return newparts, ents, bytes(bsub[:0xC]), FX, FY, info
