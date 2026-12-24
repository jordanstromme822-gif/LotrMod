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
With "scripts": true (merge_scripted) also:
  "off_map_types": {"55": [17]}: a merged level's records of these types are put off the map (Isengard: Tower Base's
      own campfire; the region has one, the Campsite's).
  "entries_from": [[55, 1]]: a merged level's own entry of that id, moved to its block, after the base's (Isengard:
      Tower Base's north entry, where Orthanc's door puts you back out).
  "campfire_entry": the fireside entry's id when the base level already has an entry 2 (Mindolluin: the Fork's, 2026-12-10).
  "campfire_first": entries in the order base, entries_from, campfire, arrivals (Isengard's, as before v302).
  "borrow_doors": [[55, 1, 57], ...]: every hero whose part of level 55 has no door into 57 gets part 1's (and the 0x12
      marker beside it): Isengard's tower and tunnel doors stay open to every hero, as they were before v302.
  "borrow_base": [{"part": 2, "types": [15], "doors_to": [53]}] (Orthanc 2026-12-23): every hero part of the BASE level
      with no record of those types (no door into those levels) gets that part's, with their (group, script) cleared
      (they named that part's scripts): Tower Levels' stairs and its door up to the hall, which only Aragorn's had.
  "script_patches": [{"level": 53, "part": 1, "script": 13, "was": hex, "commands": [hex, ...], "new": {"T": [hex,
      ...]}}] (Orthanc 2026-12-23): a merged level's script (runtime numbering) replaced, checked against its bytes
      ("was"), and new scripts added after the level's own; "{T}" in a command is that new script's number. Saruman's
      defeat: only the story variant that reached the hall in the game keeps the chapter's ending.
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
    # a level entry with no 'block' (the Westfold, 2026-12-17: slot 118, a level the game never loads, with empty groups and
    # scripts) adds no ground: its objects stand at 'at' (default 0, 0); the region's own doors and arrivals fill it
    bo = lambda e: (blocks[e['block']]['x'] * 32, blocks[e['block']]['y'] * 32) if 'block' in e else (0, 0)
    off = {e['level']: (bo(e)[0] + e.get('at', [0, 0])[0], bo(e)[1] + e.get('at', [0, 0])[1]) for e in lv}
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
    # PACK.json 'move_entries' {"id.player": [x, y]} (Harlond 2026-12-13): the slot level's own entries with that id stand at
    # x, y (level px) instead: the Docks' entries were on the pier the region cleared to the river
    _me = P.get('move_entries', {})
    bents = [struct.pack('<HH', *_me['%d.%d' % (e[4], e[5])]) + e[4:] if '%d.%d' % (e[4], e[5]) in _me else e for e in bents]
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
            ents.append(struct.pack('<HHBBBB', x, y, P.get('campfire_entry', 2), pl, 2, 0xff))
    info = dict(level_px={str(L): list(o) for L, o in off.items()}, merged_records=counts, new_doors=len(P.get('doors', [])),
                **({'dropped_off_land': {hex(k): v for k, v in dropped.items()}} if dtypes else {}))
    return newparts, ents, bytes(bsub[:0xC]), FX, FY, info


def merge_scripted(P, R, blocks, obj_parts, split_part, move, build_groups, extra, GA, GC):
    """PACK.json 'scripts': true (Edoras, 2026-12-05): like merge_levels, but every merged level keeps its own groups,
    scripts and paths (tools/region/level_scripts.py renumbers them into the base's), each hero gets the parts its own
    levels give it, and a level starts when a hero first walks into its block (tools/levelscripts: the frame hook
    runs its start, the load hook points the game's script table at the region's scripts in ROM). Records that must go (doors into walked levels, records off the land) are put
    off the map instead, so no group's item numbers change."""
    import level_scripts as LS
    rom = R.rom
    lv = P['levels']; walked = set(P.get('walked', []))
    off = {e['level']: (blocks[e['block']]['x'] * 32 + e.get('at', [0, 0])[0], blocks[e['block']]['y'] * 32 + e.get('at', [0, 0])[1]) for e in lv}
    dtypes = set(P.get('drop_off_land', []))
    pos = lambda it: struct.unpack('<HH', it[4:8])
    # a tile id, or (split_far) ('dup', tile, zone): a copy of a real tile; other tuples are the mountains' key tiles
    real = lambda t: bool(t) and (not isinstance(t, tuple) or t[0] == 'dup')
    walk = lambda x, y: 0 <= y < len(GA) and 0 <= x < len(GA[0]) and real(GA[y][x][0]) and not (GC[y][x] & 7) in (1, 2)

    def on_land(it):
        if it[0] not in dtypes: return True
        x, y = pos(it); x //= 8; y //= 8
        if not (0 <= y < len(GA) and 0 <= x < len(GA[0])): return False
        return real(GA[y][x][0])

    data = {e['level']: obj_parts(e['level']) for e in lv}
    B = lv[0]['level']; bx, by = off[B]

    def sections(d):
        op, osc, cnt, ot = struct.unpack('<HHHH', d[:8])
        return split_part(d)[0], LS.parse_paths(d[op:osc]), LS.parse_scripts(rom, d[osc:ot]), d[ot:], cnt

    # level variables (0-2, cleared at load): each level that uses them gets slots of its own
    vslots, vnext = {}, 0
    for e in lv:
        L = e['level']; used = set()
        for d in data[L][2]:
            for s in sections(d)[2]:
                for c in s:
                    if struct.unpack('<I', c[:4])[0] in (62, 63): used.add(c[4])
        vslots[L] = {}
        for v in sorted(used): vslots[L][v] = vnext; vnext += 1
    assert vnext <= 3, ('more level variables than the game clears', vslots)

    offtypes = {int(k): set(v) for k, v in P.get('off_map_types', {}).items()}

    def fix_records(items, rn, dx, dy, L, gone_doors=None):
        # gone_doors: the level's doors into walked levels, from all its groups (Flooded Field's marker of its door to
        # Tower Base is in another group than the door)
        if gone_doors is None: gone_doors = [pos(it) for it in items if it[0] == 3 and it[0xB] in walked]
        out = []
        # PACK.json 'move_doors' {level: [x, y, w, h]} (White Mountains 2026-12-12): every door of that level that stays
        # (into a level outside the region) is put at x, y (level px) with that touch box, and the 0x12 markers within 64 px
        # of a door move with it: the Campsite's story exits filled its east opening, where the road from the Pelennor comes in
        md = P.get('move_doors', {}).get(str(L))
        mdoors = [pos(it) for it in items if it[0] == 3 and it[0xB] not in walked] if md else []
        for it in items:
            m_ = bytearray(move(it, dx, dy))
            if md and it[0] == 3 and it[0xB] not in walked:
                struct.pack_into('<HHBB', m_, 4, md[0] + dx, md[1] + dy, md[2], md[3]); moved_doors.append((L, it[0xB]))
            elif md and it[0] == 0x12 and any(abs(pos(it)[0] - x) <= 64 and abs(pos(it)[1] - y) <= 64 for x, y in mdoors):
                x0, y0 = min(mdoors, key=lambda q: abs(q[0] - pos(it)[0]) + abs(q[1] - pos(it)[1]))
                struct.pack_into('<HH', m_, 4, pos(it)[0] - x0 + md[0] + dx, pos(it)[1] - y0 + md[1] + dy)
            door = it[0] == 3 and it[0xB] in walked
            mark = it[0] == 0x12 and any(abs(pos(it)[0] - x) <= 64 and abs(pos(it)[1] - y) <= 64 for x, y in gone_doors)
            if door or mark or it[0] in offtypes.get(L, ()) or not on_land(m_):
                struct.pack_into('<HH', m_, 4, *LS.OFF_MAP); dropped.append((L, it[0]))
            out.append(bytes(rn.record(m_)))
        return out

    def move_paths(paths, dx, dy):
        out = []
        for p in paths:
            q = []
            for pt in p:
                pt = bytearray(pt); x, y = struct.unpack('<HH', pt[:4]); struct.pack_into('<HH', pt, 0, x + dx, y + dy); q.append(pt)
            out.append(q)
        return out

    ident = {i: i for i in range(256)}
    dropped, pruned, moved_doors, patched, borrowed = [], [], [], [], []
    # the base: part 0 and its hero parts, moved to its block (records, their coordinates, paths and script commands)
    rnB = LS.Renumber(ident, ident, ident, {**ident, **vslots[B]}, bx, by, walked)
    bsub, bents, bparts = data[B]
    g0B, p0B, s0B, t0B, c0B = sections(bparts[0])
    gone = lambda gs: [pos(it) for g in gs for it in g['items'] if it[0] == 3 and it[0xB] in walked]
    part0 = dict(groups=[dict(b1=g['b1'], items=fix_records(g['items'], rnB, bx, by, B, gone(g0B))) for g in g0B],
                 paths=move_paths(p0B, bx, by), scripts=[[rnB.command(c) for c in s] for s in s0B], tail=t0B, cnt=c0B)
    # the loader takes part 0's first group and first script only (0x0800C16C, 0x0800C3AC) and all of its paths
    assert len(part0['groups']) == 1 and len(part0['scripts']) >= 1, ('part 0 layout', len(part0['groups']), len(part0['scripts']))
    n0g, n0s, n0p = 1, 1, len(part0['paths'])
    rom_scripts = [None]

    def build(pt):
        p = bytearray(8) + build_groups(pt['groups'])
        o_paths = len(p); p += LS.build_paths(pt['paths'])
        o_scripts = len(p); p += LS.build_scripts(pt['scripts'])
        o_tail = len(p); p += pt['tail']
        struct.pack_into('<HHHH', p, 0, o_paths, o_scripts, pt['cnt'], o_tail)
        return bytes(p)

    # hero -> one part per combination of the levels' own hero parts (sub header byte 1 + hero)
    combos, heromap = [], []
    for h in range(8):
        c = tuple(data[e['level']][0][1 + h] for e in lv)
        if c not in combos: combos.append(c)
        heromap.append(1 + combos.index(c))

    info_levels = {}
    newparts = [build(part0)]
    for ci, combo in enumerate(combos):
        kb = combo[0]
        gB, pB, sB, tB, cB = sections(bparts[kb])
        groups = [dict(b1=g['b1'], items=fix_records(g['items'], rnB, bx, by, B, gone(g0B[:1] + gB))) for g in gB]
        paths = move_paths(pB, bx, by)
        scripts = [[rnB.command(c) for c in s] for s in sB]
        groups[0]['items'] += list(extra)
        for bb in P.get('borrow_base', []):
            if bb['part'] == kb: continue
            mine = [it for g in gB for it in g['items']]
            take = [it for g in sections(bparts[bb['part']])[0] for it in g['items']
                    if (it[0] in bb.get('types', []) and not any(m[0] == it[0] for m in mine))
                    or (it[0] == 3 and it[0xB] in bb.get('doors_to', []) and not any(m[0] == 3 and m[0xB] == it[0xB] for m in mine))]
            for it in take:
                it = bytearray(it)
                for kind, o in LS.RECS.get(it[0], []):
                    if kind == 'gs' and o + 1 < len(it): it[o] = it[o + 1] = 0
                    elif kind == 's' and o < len(it): it[o] = 0
                groups[0]['items'].append(bytes(rnB.record(move(bytes(it), bx, by))))
            borrowed.append((kb, bb['part'], len(take)))
        if ci == 0: print('base', B, 'records', sum(len(g['items']) for g in groups), 'runtime bytes', sum(len(it) + 10 for g in groups for it in g['items']), 'extra', len(extra), sum(len(it) + 10 for it in extra), 'by type', sorted(__import__('collections').Counter(it[0] for it in extra).items()))
        starts = []                                  # (level, rect px, part-0 group, script, first group, start script)
        for e, km in zip(lv[1:], combo[1:]):
            L = e['level']; dx, dy = off[L]
            msub, ments, mparts = data[L]
            gA, pA, sA, _, _ = sections(mparts[0]); gP, pP, sP, _, _ = sections(mparts[km])
            mg, mp, ms = gA[:1] + gP, pA + pP, sA[:1] + sP     # the level's runtime numbering (the loader takes part 0's
            q0g, q0p, q0s = len(groups), len(paths), len(scripts)   # first group, first script and all its paths)
            for sp in P.get('script_patches', []):
                if sp['level'] != L or sp['part'] != km: continue
                names = {k: len(ms) + i for i, k in enumerate(sp.get('new', {}))}
                def fill(h):
                    c = bytearray.fromhex(''.join('%02x' % names[t[1:-1]] if t.startswith('{') else t for t in h.split()))
                    op = struct.unpack('<I', c[:4])[0]
                    assert len(c) == LS.oplen(rom, op), ('script_patches: command length', h, LS.oplen(rom, op))
                    return c
                was = b''.join(bytes(c) for c in ms[sp['script']]).hex()
                assert was == sp['was'].replace(' ', ''), ('script_patches: script changed', L, km, sp['script'], was)
                ms = ms + [[fill(c) for c in cmds] for cmds in sp.get('new', {}).values()]
                ms[sp['script']] = [fill(c) for c in sp['commands']]
                patched.append((L, km, sp['script'], names))
            pmap = {p: n0p + q0p + p for p in range(len(mp))}
            # only the scripts something can run (one copy of scripts with the same bytes), only the groups they or a
            # record can name
            recs = [it for g in mg for it in g['items']]
            keep = LS.reachable(recs, ms, (0, 1))
            smap, first = {s: 0 for s in range(256)}, {}
            for s in keep:
                k = b''.join(bytes(c) for c in ms[s])
                if k not in first: first[k] = n0s + q0s + len(first)
                smap[s] = first[k]
            gkeep = sorted(g for g in LS.used_groups(recs, [ms[s] for s in keep]) if g < len(mg))
            gmap = {g: 0 for g in range(256)}
            for j, g in enumerate(gkeep): gmap[g] = n0g + q0g + j
            assert max(gmap.values()) < 256 and max(smap.values()) < 256, ('region too big', L, len(gkeep), len(first))
            rn = LS.Renumber(gmap, smap, pmap, {**ident, **vslots[L]}, dx, dy, walked, LS.MERGED_DROP)
            groups += [dict(b1=mg[g]['b1'], items=fix_records(mg[g]['items'], rn, dx, dy, L, gone(mg))) for g in gkeep]
            # PACK.json 'borrow_doors': a door of another hero's part of this level (and the 0x12 markers within 64 px),
            # for heroes whose own part has none into that level; their (group, script) are 0 (none), so they go in group 0
            for bl, bk, to in P.get('borrow_doors', []):
                if bl != L or any(it[0] == 3 and it[0xB] == to for g in mg for it in g['items']): continue
                bg = sections(mparts[bk])[0]
                bd = [it for g in bg for it in g['items'] if it[0] == 3 and it[0xB] == to]
                assert len(bd) == 1 and bd[0][0xC] == 0, ('borrow_doors', bl, bk, to)
                near = [it for g in bg for it in g['items'] if it[0] == 0x12 and abs(pos(it)[0] - pos(bd[0])[0]) <= 64 and abs(pos(it)[1] - pos(bd[0])[1]) <= 64]
                assert all(it[8:10] == b'\0\0' for it in near), ('borrowed marker runs a script', near)
                groups[0]['items'] += [move(it, dx, dy) for it in bd + near]
            paths += move_paths(mp, dx, dy)
            done = set()
            for s in keep:
                if smap[s] not in done: done.add(smap[s]); scripts.append([rn.command(bytearray(c)) for c in ms[s]])
            pruned.append((L, len(ms), len(keep), len(first), len(mg), len(gkeep)))
            if ci == 0:
                kr = [it for g in gkeep for it in mg[g]['items']]
                print('level', L, 'scripts', len(ms), '->', len(first), 'groups', len(mg), '->', len(gkeep), 'records', len(recs), '->', len(kr), 'runtime bytes', sum(len(it) + 10 for it in kr) + 4 * len(gkeep), 'paths', sum(4 + 8 * len(q) for q in mp) + 2 * len(mp))
            # the level's own map (layer A map header: width, 0, height, 0 in 32 px cells), clipped to its block: two
            # levels can share a block (Helm's Deep's Hornburg Valley)
            b = blocks[e['block']]; mh = R.decomp(R.entry(L)[2])[:4]
            rect = (max(dx, b['x'] * 32), max(dy, b['y'] * 32), min(dx + mh[0] * 32, (b['x'] + b['w']) * 32), min(dy + mh[2] * 32, (b['y'] + b['h']) * 32))
            starts.append((L, rect, gmap[0], smap[0], gmap[1], smap[1]))
            info_levels[str(L)] = dict(rect=list(rect), start=[gmap[0], smap[0], gmap[1], smap[1]])
        assert n0g + len(groups) <= 256 and n0s + len(scripts) <= 256, ('region too big', len(groups), len(scripts))
        # the scripts stay in ROM (tools/levelscripts): the part keeps none, and its sub table entry points at the whole
        # runtime table (part 0's script, then these), which the load hook makes the game's script table
        newparts.append(build(dict(groups=groups, paths=paths, scripts=[], tail=tB, cnt=cB)))
        # ROM block for the load and frame hooks (tools/levelscripts/ls.s): +0 the runtime script table's address
        # (filled in by pack.py), +4 count, then per merged level its rectangle (u16 x0, y0, x1, y1 px) and the
        # (group, script) pairs of its start: part 0's, then its own first group and start script
        assert len(starts) <= 32
        blk = struct.pack('<II', 0, len(starts)) + b''.join(struct.pack('<4H4B', *r, *gs) for _, r, *gs in starts)
        rom_scripts.append((blk, LS.build_scripts([part0['scripts'][0]] + scripts)))
        rt = sum(2 + 2 * len(g['items']) + sum(len(it) + 8 for it in g['items']) for g in groups) + 2 + 2 * len(groups)
        info_levels['part%d' % (ci + 1)] = dict(groups=n0g + len(groups), scripts=n0s + len(scripts), paths=n0p + len(paths), first_group_records=len(groups[0]['items']), runtime_group_bytes=rt)
    sub = bytes([len(newparts)] + heromap + [0xFF] * 3)

    def shift(e, dx, dy):
        x, y = struct.unpack('<HH', e[:4]); return struct.pack('<HH', x + dx, y + dy) + e[4:]
    # PACK.json 'move_entries' {"id.player": [x, y]} (Harlond 2026-12-13): the slot level's own entries with that id stand at
    # x, y (level px) instead: the Docks' entries were on the pier the region cleared to the river
    _me = P.get('move_entries', {})
    bents = [struct.pack('<HH', *_me['%d.%d' % (e[4], e[5])]) + e[4:] if '%d.%d' % (e[4], e[5]) in _me else e for e in bents]
    ents = [shift(e, bx, by) for e in bents]
    for L, eid in P.get('entries_from', []):
        ents += [shift(e, *off[L]) for e in data[L][1] if e[4] == eid]
    if not P.get('campfire_first'): ents += arrivals(P, GA, GC)
    FX = FY = None
    if 'campfire_level' in P:
        CL = P['campfire_level']; cx, cy = off[CL]
        fires = [pos(it) for k in (1, 0) for g in split_part(data[CL][2][k])[0][:1 if k == 0 else None] for it in g['items'] if it[0] == 0x11 and it[8] == 1]
        # (Dimholt 2026-12-07) the Campsite (19) keeps its fire in part 0's first group, which every hero loads
        assert fires, 'no campfire in level %d' % CL
        FX, FY = fires[0][0] + cx, fires[0][1] + cy
        wk = lambda x, y: walk(x // 8, y // 8)
        # PACK.json 'campfire_offsets' [[dx, dy], [dx, dy]] (Morgul 2026-12-12): where the two players stand from the fire
        # (the Morgul Campsite's fire is just above its cliff, so a step below it is rock)
        for pl, (dx, dy) in enumerate(P.get('campfire_offsets', [(-20, 55), (20, 58)])):
            x, y = FX + dx, FY + dy
            assert wk(x, y), ('campfire entry blocked', x, y)
            ents.append(struct.pack('<HHBBBB', x, y, P.get('campfire_entry', 2), pl, 2, 0xff))
    if P.get('campfire_first'): ents += arrivals(P, GA, GC)
    import collections as C_
    info = dict(level_px={str(L): list(o) for L, o in off.items()}, scripts=info_levels, hero_parts=heromap,
                level_vars={str(k): v for k, v in vslots.items() if v}, scripts_kept=[list(x) for x in pruned], _rom_scripts=rom_scripts, script_patches=[[L_, k_, s_, n_] for L_, k_, s_, n_ in patched], borrowed=borrowed, off_map={'%d/0x%X' % k: n for k, n in C_.Counter(dropped).items()}, **({'moved_doors': ['%d->%d' % k for k in moved_doors]} if moved_doors else {}))
    return newparts, ents, sub, FX, FY, info
