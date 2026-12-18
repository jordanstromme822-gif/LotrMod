#!/usr/bin/env python3
"""Build a region from its recipe, every step from the ROM up (Phase 2, 2026-12-04).

    python3 tools/region/build.py RECIPE.json ROM WORK_DIR [--check DIR] [--only STEP] [--force]

RECIPE.json (e.g. tools/region/isengard.build.json): {"name": ..., "steps": [{"id": "ground", "why": "...",
"run": [[tool, arg, ...], ...], "env": {...}}, ...], "check": {"STEP/FILE": "PUBLISHED NAME", ...}}.
Steps run in order from the repo root, each into WORK_DIR/<id>. In an argument
  {ROM} = the ROM, {OUT} = this step's directory, {<id>} = an earlier step's directory,
  {CFG:path} = a repo JSON config with the same {..} tokens filled in (written into the step's directory).
A tool name ending in .py runs with this Python. A step is skipped when its command, its tools and every file it reads
are unchanged since it last ran (WORK_DIR/<id>/.done holds their hash), so changing one config re-runs that step and
everything after it. --check DIR compares the recipe's "check" files with a published site (DIR/<published name>) or
any folder holding them, byte for byte, and exits 1 on a difference. --only STEP stops after that step.

Game data lives only in WORK_DIR (it is the game's own tiles); the repo holds the tools, configs and recipe.
"""
import hashlib, json, os, re, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
recipe_path, rom, work = sys.argv[1:4]
rom, work = os.path.abspath(rom), os.path.abspath(work)
opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
R = json.load(open(recipe_path))
os.makedirs(work, exist_ok=True)

def fill(s, sid):
    def sub(m):
        k = m.group(1)
        if k == 'ROM': return rom
        if k == 'OUT': return os.path.join(work, sid)
        if k == 'WORK': return work
        if k.startswith('CFG:'):
            src = k[4:]; txt = open(os.path.join(REPO, src)).read()
            txt = re.sub(r'\{(\w+)\}', lambda n: os.path.join(work, n.group(1)).replace('\\', '/') if n.group(1) in ids else n.group(0), txt)
            dst = os.path.join(work, sid, os.path.basename(src)); open(dst, 'w').write(txt); return dst
        assert k in ids, 'unknown token {%s} in step %s' % (k, sid)
        return os.path.join(work, k)
    return re.sub(r'\{([\w:./-]+)\}', sub, s)

def digest(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(p.encode())
        if os.path.isfile(p): h.update(hashlib.sha256(open(p, 'rb').read()).digest())
        elif os.path.isdir(p):
            code = p.startswith(os.path.join(REPO, 'tools') + os.sep)   # a tool's folder: only its code, not the configs beside it
            for f in sorted(os.listdir(p)):
                q = os.path.join(p, f)
                if os.path.isfile(q) and not f.startswith('.') and (not code or f.endswith('.py')): h.update(f.encode() + hashlib.sha256(open(q, 'rb').read()).digest())
    return h.hexdigest()

ids = [s['id'] for s in R['steps']]
dirty = '--force' in sys.argv
t_all = time.time()
for st in R['steps']:
    sid = st['id']; d = os.path.join(work, sid); os.makedirs(d, exist_ok=True)
    cmds = [[fill(a, sid) for a in c] for c in st['run']]
    # inputs: tools and configs named in the commands, earlier steps' files they read (their directories), the ROM
    reads = set()
    for c in cmds:
        for a in c:
            p = a if os.path.isabs(a) else os.path.join(REPO, a)
            if os.path.exists(p) and not p.startswith(d + os.sep) and p != d:
                reads.add(os.path.dirname(p) if os.path.isfile(p) and p.startswith(work + os.sep) else p)
    for c in st['run']:   # a {CFG:path} config is written into the step's own folder: its repo file is the input
        for a in c:
            for m in re.findall(r'\{CFG:([^}]+)\}', a): reads.add(os.path.join(REPO, m))
    for c in cmds:   # the tool's own folder holds the helpers it imports
        if c[0].endswith('.py'): reads.add(os.path.dirname(os.path.join(REPO, c[0])))
    key = digest(sorted(reads) + [json.dumps(cmds), json.dumps(st.get('env', {}))])
    done = os.path.join(d, '.done')
    if not dirty and os.path.exists(done) and open(done).read() == key:
        print('%-12s unchanged' % sid); continue
    dirty = True   # every later step runs again too
    if os.path.exists(done): os.remove(done)
    t = time.time()
    for c in cmds:
        argv = [sys.executable, os.path.join(REPO, c[0])] + c[1:] if c[0].endswith('.py') else c
        env = dict(os.environ, **st.get('env', {}))
        r = subprocess.run(argv, cwd=REPO, env=env, stdout=open(os.path.join(d, '.log'), 'a'), stderr=subprocess.STDOUT)
        if r.returncode:
            print('%-12s FAILED (%s), see %s' % (sid, ' '.join(c[:2]), os.path.join(d, '.log'))); sys.exit(1)
    open(done, 'w').write(key)
    print('%-12s built in %.0f s  (%s)' % (sid, time.time() - t, st.get('why', '')))
    if opt('--only') == sid: break
print('%s built in %.0f s -> %s' % (R['name'], time.time() - t_all, work))

if opt('--check'):
    bad = 0
    for mine, pub in R.get('check', {}).items():
        a = os.path.join(work, mine); b = os.path.join(opt('--check'), pub)
        if not os.path.exists(b): b = os.path.join(opt('--check'), os.path.basename(mine))
        same = os.path.exists(a) and os.path.exists(b) and open(a, 'rb').read() == open(b, 'rb').read()
        print('%-6s %s = %s' % ('same' if same else 'DIFF', mine, b)); bad += not same
    print('check:', 'PASS' if not bad else '%d file(s) differ' % bad); sys.exit(1 if bad else 0)
