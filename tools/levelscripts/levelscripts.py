#!/usr/bin/env python3
"""Joined regions keep every merged level's story (2026-12-05): ls.s at ROM 0x285000 (the zero run after bigsprites and
the big-map stubs). ls_load is reached from the level load's call of the object loader (0x08031A34), ls_frame from the
gameplay tick's call of bm_frame (0x08031ED4, after tools/bigmap). A level whose part entries hold 0 at +4 (every
level of the game) loads and plays exactly as before.
  python3 levelscripts.py --js            the page's OLD/NEW byte lists (recomp/page/src/007-buildgame.js)
  python3 levelscripts.py --funcs TOML    add the stub to a game-link toml as [[extra_func]] (engine regen)"""
import os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 0x285000
import importlib.util
_bm = importlib.util.spec_from_file_location('bigmap', os.path.join(HERE, '..', 'bigmap', 'bigmap.py'))
bigmap = importlib.util.module_from_spec(_bm); _bm.loader.exec_module(bigmap)
BM_FRAME = bigmap.assemble()[1]['bm_frame']
SITES = [(0x31A34, 0x0800C044, 'ls_load'), (0x31ED4, BM_FRAME, 'ls_frame')]


def thumb_bl(src, dst):
    off = (dst - (src + 4)) >> 1
    return struct.pack('<HH', 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def assemble():
    d = tempfile.mkdtemp()
    o, e, b = (os.path.join(d, n) for n in ('l.o', 'l.elf', 'l.bin'))
    subprocess.check_call(['llvm-mc', '-triple=thumbv4t-none-eabi', '-filetype=obj', os.path.join(HERE, 'ls.s'), '-o', o])
    subprocess.check_call(['ld.lld', '-Ttext=0x%08X' % (0x08000000 + BASE), '--defsym=obj_load=0x0800C045', '--defsym=start_gs=0x0800C4AD', '--defsym=mem_set=0x08032D9D', '--defsym=bm_frame=0x%08X' % (BM_FRAME | 1), '-e', '0', o, '-o', e])
    subprocess.check_call(['llvm-objcopy', '-O', 'binary', '-j', '.text', e, b])
    syms = {}
    for line in subprocess.check_output(['llvm-nm', e]).decode().split('\n'):
        p = line.split()
        if len(p) == 3: syms[p[2]] = int(p[0], 16)
    return open(b, 'rb').read(), syms


def patches():
    code, syms = assemble()
    return [(BASE, bytes(len(code)), code)] + [(at, thumb_bl(0x08000000 + at, old), thumb_bl(0x08000000 + at, syms[name])) for at, old, name in SITES], syms


if __name__ == '__main__':
    ps, syms = patches()
    if sys.argv[1] == '--js':
        old = ', '.join('[0x%X, "%s"]' % (o, a.hex()) for o, a, _ in ps)
        new = ', '.join('[0x%X, "%s"]' % (o, b.hex()) for o, _, b in ps)
        print('      // Joined regions keep every merged level\'s story (tools/levelscripts): the object load goes through ls_load (big\n'
              '      // buffer, scripts from ROM) and the tick through ls_frame (a merged level starts when a hero walks in).\n'
              '      { const LS_OLD = [%s];\n        const LS_NEW = [%s];\n'
              '        if (LS_OLD.every(([o, h]) => eq(o, h))) LS_NEW.forEach(([o, h]) => game.set(hexBytes(h), o)); }' % (old, new))
    elif sys.argv[1] == '--funcs':
        toml = sys.argv[2]; MARK = '# ---- level scripts stub (levelscripts.py) ----'
        t = open(toml).read()
        if MARK in t: t = t[:t.index(MARK)].rstrip() + '\n'
        t = t.rstrip() + '\n\n' + MARK + '\n' + ''.join('\n[[extra_func]]\naddr = 0x%08X\nmode = "thumb"\n' % syms[n] for n in ('ls_load', 'ls_frame'))
        open(toml, 'w').write(t); print('level scripts stubs', hex(syms['ls_load']), hex(syms['ls_frame']))
    else:
        r = bytearray(open(sys.argv[1], 'rb').read())
        for o, a, b in ps:
            assert r[o:o + len(a)] == a, hex(o)
            r[o:o + len(b)] = b
        open(sys.argv[2], 'wb').write(r)
        print('patched', ' '.join('%s=%x' % (k, v) for k, v in sorted(syms.items())))
