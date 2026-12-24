#!/usr/bin/env python3
"""Champions (Phase 4 item 3, 2026-12-24): two calls into link_main.cpp's champion code, put in the generated C++.

    python3 champpatch.py <generated dir>

- The enemy drop routine 0x0803A6E8(enemy): rotk_champ_drop_enter(r0) on entry (a champion's drop row).
- The magic roll's rand(1, 100) result at 0x0803AC1E: 100 on a champion's first kill (the higher table entry).
- The kill's experience, before 0x08011A28's two calls that give it (0x08011A58, 0x08011A7C): rotk_champ_xp(enemy r3,
  xp r0), three times as much for a champion. Put before the call's label, at the end of the instruction before, so a
  yield and resume at the call can't multiply it twice.
Running it again changes nothing.
"""
import glob, os, sys
D = sys.argv[1]
DECL = 'extern "C" void rotk_champ_drop_enter(uint32_t enemy);\nextern "C" int rotk_champ_tier(void);\nextern "C" uint32_t rotk_champ_xp(uint32_t enemy, uint32_t xp);\n'
SITES = [('    /* 0803A6E8  0803a6e8 T stm', '    rotk_champ_drop_enter(g_cpu.R[0]);   /* LotrMod champions */\n'),
         ('    /* 0803AC1E  0803ac1e T adds r5,r0,#0x0 */', '    if (rotk_champ_tier()) g_cpu.R[0] = 100u;   /* LotrMod champions: first kill */\n'),
         ('L_08011A58:', '    g_cpu.R[0] = rotk_champ_xp(g_cpu.R[3], g_cpu.R[0]);   /* LotrMod champions: experience (8011A58) */\n'),
         ('L_08011A7C:', '    g_cpu.R[0] = rotk_champ_xp(g_cpu.R[3], g_cpu.R[0]);   /* LotrMod champions: experience (8011A7C) */\n')]
done = 0
for f in sorted(glob.glob(os.path.join(D, 'recompiled_*.cpp'))):
    s = open(f, encoding='utf-8', newline='').read(); c = s
    for mark, line in SITES:
        if mark in s and line not in s:
            assert s.count(mark) == 1, (f, mark)
            s = s.replace(mark, line + mark); done += 1
        elif line in s: done += 1
    if (s != c or any(l in s for _, l in SITES)) and DECL not in s: c = None
    if s != c:
        if DECL not in s:
            i = s.index('#include "recompiled.h"'); i = s.index('\n', i) + 1; s = s[:i] + DECL + s[i:]
        open(f, 'w', encoding='utf-8', newline='').write(s); print('champions:', os.path.basename(f))
assert done == 4, ('champion sites found', done)
