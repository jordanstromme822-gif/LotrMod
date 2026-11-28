#!/usr/bin/env python3
"""Add the save-on-exit hooks (tools/autosave, ROM 0x93000, reached through the state table) to the end of a
game-link toml as [[extra_func]] entries, so the one engine compiles them natively and link games can run them
(the interpreter path stops in link mode). Run after feelfuncs.py.

  python3 autosavefuncs.py <autosave.sym> <game-link.toml>
"""
import sys
sym, toml = sys.argv[1:3]
s = dict(l.split() for l in open(sym))
MARK = "# ---- save on exit hooks (autosavefuncs.py) ----"
t = open(toml).read()
if MARK in t: t = t[:t.index(MARK)].rstrip() + "\n"
t = t.rstrip() + "\n\n" + MARK + "\n"
for n in ("as_play", "as_bag"):
    t += "\n[[extra_func]]\naddr = 0x%08X\nmode = \"thumb\"\n" % int(s[n], 16)
open(toml, "w").write(t)
print("autosave entries", [s[n] for n in ("as_play", "as_bag")])
