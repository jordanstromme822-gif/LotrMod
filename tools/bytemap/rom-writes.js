// Byte map, part 1: every byte the Play Room page changes in the game ROM, who changed it, and where two
// features change the same bytes (2026-11-23, Phase 1.5).
//
//   node tools/bytemap/rom-writes.js SITE_DIR ROM OUT.json
//
// SITE_DIR is a local copy of the Play Room (index.html + wide/ ...). The page is opened headless; while it builds the
// patched ROM (buildGame), every array of 16 MB or more is watched: index writes and .set() calls are recorded with the
// page line that made them. The owner of a write is the nearest comment above that line naming a version (vNNN) or
// tool, so the map stays readable without anyone writing it by hand. A byte changed by two different page lines is an
// overlap; overlaps that are meant (a later version replacing an earlier patch) are listed in allow.json with a reason.
// Exit code 1 when an overlap is not in allow.json (BM_ALLOW=file to use another list). BM_VERBOSE=1 prints progress and,
// if the game doesn't start, what the page was doing. Takes about 3 minutes on v293.
//
// How it watches (2026-12-03): only arrays of 16 MB or more made while buildGame runs (the page is served with each
// buildGame(...) call wrapped), including slice() copies; whole-ROM copies into a bigger array keep each byte's owner;
// a .set() records the span it changes. buildGame's result leaves as the real array, so the engine never sees the watcher.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, ROM, OUT] = process.argv.slice(2);
if (!dir || !ROM || !OUT) { console.error('usage: node rom-writes.js SITE_DIR ROM OUT.json'); process.exit(2); }
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : 'text/plain';
const WATCH = () => {
  const Real = Uint8Array, BIG = 0x1000000, log = [], lines = new Map();
  const site = () => { const s = new Error().stack.split('\n'); for (const l of s) { const m = /site\.test\/(?:index\.html)?:(\d+):\d+/.exec(l); if (m && !/WATCH/.test(l)) return +m[1]; } if (!window.__bmStack) window.__bmStack = s.slice(0, 8).join(' | '); return 0; };
  // kept small: a write that continues the last run from the same line extends it (millions of byte writes become a
  // few thousand runs), and runs are packed in a growing Int32Array, so the watcher doesn't starve the engine of memory
  let buf = new Int32Array(3 << 16), n = 0;
  const rec = (t, off, len, line, changed) => { if (!changed) return;
    if (n && buf[n - 1] === line && buf[n - 3] + buf[n - 2] === off) { buf[n - 2] += len; return; }
    if (n + 3 > buf.length) { const b2 = new Int32Array(buf.length * 2); b2.set(buf); buf = b2; }
    buf[n++] = off; buf[n++] = len; buf[n++] = line; };
  Object.defineProperty(window, '__bmLog', { get: () => { const o = []; for (let i = 0; i < n; i += 3) o.push([buf[i], buf[i + 1], buf[i + 2]]); return o; } });
  window.__bmRuns = () => n / 3;
  window.__bmStack = null; window.__bmTop = () => { const h = {}; for (let i = 0; i < n; i += 3) { const k = buf[i + 2]; h[k] = (h[k] || 0) + 1; } return Object.entries(h).sort((a, b) => b[1] - a[1]).slice(0, 12); };
  const wrap = (t) => new Proxy(t, {
    get(o, k) {
      if (k === 'set') return (src, at = 0) => { at |= 0; const n = src.length, line = site();
        // copying a whole ROM into a bigger array (buildGame grows the game a few times) keeps every byte's owner
        if (at === 0 && n >= BIG) return o.set(src.__raw || src, 0);
        // record the span this call really changes (first to last changed byte; equal bytes inside it were written too)
        let a = 0, z = n; while (a < n && o[at + a] === src[a]) a++; while (z > a && o[at + z - 1] === src[z - 1]) z--; if (z > a) rec(o, at + a, z - a, line, true);
        else if (n >= 4096) rec(o, at, n, line, true);   // a big block that changes nothing yet: a placeholder filled later (REGION), still owned
        return o.set(src, at); };
      if (k === '__raw') return o;
      const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; },
    set(o, k, v) { if (typeof k === 'string' && /^\d+$/.test(k)) { const i = +k, b = v & 255; if (o[i] !== b) rec(o, i, 1, site(), true); } o[k] = v; return true; },
  });
  const P = new Proxy(Real, { construct(T, args) { const a = Reflect.construct(T, args); return on && a.length >= BIG && !(args[0] instanceof ArrayBuffer || (typeof SharedArrayBuffer !== 'undefined' && args[0] instanceof SharedArrayBuffer)) ? wrap(a) : a; } });   // views over a buffer (the engine's own memory) are not watched
  window.Uint8Array = P;
  // copies made with slice() don't pass through the constructor (installHeroes starts from romBytes.slice())
  { const sl = Real.prototype.slice; Real.prototype.slice = function (...a) { const r = sl.apply(this, a); return on && r.length >= BIG ? wrap(r) : r; }; }
  // only arrays made while buildGame runs are watched (the engine's own wasm bytes are big too and must stay real)
  let on = false; window.__bmRun = (f) => { on = true; try { const v = f(); const r = (v && v.__raw) || v; window.__bmBuilt = r; return r; } finally { on = false; } };
  // a watched array is a Proxy, which IndexedDB can't store (the page caches its ROMs there): store the real array
  const un = (v, d = 0) => { if (!v || typeof v !== 'object' || d > 3) return v; if (v.__raw) return v.__raw; if (Array.isArray(v)) return v.map(x => un(x, d + 1));
    if (Object.getPrototypeOf(v) === Object.prototype) { const o = {}; for (const k of Object.keys(v)) o[k] = un(v[k], d + 1); return o; } return v; };
  // the same for the browser's own byte readers (the page gzips the built ROM through a Blob before caching it)
  { const B = window.Blob; window.Blob = function (parts, o) { return new B(un(parts), o); }; window.Blob.prototype = B.prototype;
    const F = window.File; window.File = function (parts, n, o) { return new F(un(parts), n, o); }; window.File.prototype = F.prototype;
    const R = window.Response; window.Response = function (b, o) { return new R(un(b), o); }; window.Response.prototype = R.prototype;
    const d = TextDecoder.prototype.decode; TextDecoder.prototype.decode = function (v, o) { return d.call(this, un(v), o); };
    if (crypto.subtle) { const g = crypto.subtle.digest.bind(crypto.subtle); crypto.subtle.digest = (a, v) => g(a, un(v)); } }
  for (const m of ['put', 'add']) { const f = IDBObjectStore.prototype[m]; IDBObjectStore.prototype[m] = function (v, ...r) { return f.call(this, un(v), ...r); }; }
};
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 844, height: 390 } });
  await ctx.route('https://site.test/**', async r => { const u = new URL(r.request().url()); let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html');
    try { let body = fs.readFileSync(f);
      // the built ROM leaves buildGame as the real array, so the engine and the browser never see the watcher
      // (the same number of lines, so page line numbers stay right)
      if (f.endsWith('index.html')) body = body.toString('utf8').replace(/(?<!function )buildGame\(([^()]*)\)/g, '__bmRun(() => buildGame($1))');
      await r.fulfill({ status: 200, body, headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
  const p = await ctx.newPage(); await p.addInitScript(WATCH);
  p.on('pageerror', e => console.log('pageerror', e.message));
  if (process.env.BM_VERBOSE) p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('console', m.type(), m.text().slice(0, 300)); });
  await p.addInitScript(() => window.addEventListener('unhandledrejection', e => console.error('unhandled', e.reason && (e.reason.stack || e.reason))));
  await p.goto('https://site.test/');
  await p.setInputFiles('#rom', ROM);
  await p.waitForFunction(() => !document.getElementById('play').disabled, null, { timeout: 300000 });
  await p.click('#play');
  { const t0 = Date.now(); for (;;) {   // wait for the game to run, saying how far the build has got
    const st = await p.evaluate(() => ({ w: window.__bmRuns ? __bmRuns() : -1, f: window.GbrHost ? GbrHost.frames : -1, m: !!window.__wideM, t: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 120) }));
    if (st.m && st.f > 5) break;
    if (Date.now() - t0 > +(process.env.BM_WAIT || 1200000)) { if (process.env.BM_VERBOSE) { console.log('page', JSON.stringify(await p.evaluate(() => ({ err: window.__lastErr, cls: document.body.className, stage: !!document.getElementById('stage') && !document.getElementById('stage').hidden, ejs: typeof window.EJS_emulator, wl: (window.__wideLog || []).slice(-8), ps: (document.getElementById('playStatus') || {}).textContent, gu: String(window.EJS_gameUrl).slice(0, 60) })))); await p.screenshot({ path: OUT + '.stuck.png' }); const c = await ctx.newCDPSession(p); await c.send('Debugger.enable'); const ev = new Promise(r => c.once('Debugger.paused', r)); await c.send('Debugger.pause'); const pz = await Promise.race([ev, new Promise(r => setTimeout(() => r(null), 10000))]); console.log('stuck at', pz ? JSON.stringify(pz.callFrames.slice(0, 8).map(f => [f.functionName, f.location.lineNumber + 1])) : 'no pause'); } throw new Error('the game never started: ' + JSON.stringify(st)); }
    if (process.env.BM_TOP && Date.now() - t0 > 15000) { console.log('top', JSON.stringify(await p.evaluate(() => [__bmTop(), __bmStack]))); process.exit(0); }
    if (process.env.BM_VERBOSE) console.log(Math.round((Date.now() - t0) / 1000) + 's', JSON.stringify(st));
    await p.waitForTimeout(20000); } }
  const log = await p.evaluate(() => { window.__bmDone = 1; return window.__bmLog; });
  // a SHA-256 of every 4 KB page of the built ROM, so tools/bytemap/change-report.js can say which pages an update changes
  const pages = await p.evaluate(async () => { const g = window.__bmBuilt, out = [];
    for (let a = 0; a < g.length; a += 4096) { const h = new Uint8Array(await crypto.subtle.digest('SHA-256', g.slice(a, a + 4096)));
      out.push(Array.from(h.subarray(0, 8), x => x.toString(16).padStart(2, '0')).join('')); } return out; });
  await b.close();
  // owners from the page source: nearest comment above the line naming a version or a tool
  const src = fs.readFileSync(path.join(dir, 'index.html'), 'utf8').split('\n');
  const NAME = /\/\/.*?\b(v\d{2,3}[a-z]?\b[^.;]{0,80}|tools\/[\w\/.-]+)/;
  // a comment on the line itself, else the nearest whole-line comment above (a trailing comment belongs to its own line)
  const owner = (line) => { const own = NAME.exec(src[line - 1] || ''); if (own) return own[1].trim();
    const CM = /^\s*\/\//, BARE = /\b(v\d{2,3}[a-z]?\b[^.;]{0,80}|tools\/[\w\/.-]+)/;
    for (let j = line - 2; j >= 0 && j > line - 400; j--) { if (!CM.test(src[j] || '')) continue;
      let top = j; while (top > 0 && CM.test(src[top - 1])) top--;   // the block's headline names the feature
      for (let k = top; k <= j; k++) { const m = BARE.exec(src[k].split('//').slice(1).join('//')); if (m) return m[1].trim(); }
      j = top; }
    return 'line ' + line; };
  const own = new Map(); const ranges = [];
  for (const [off, len, line] of log) { if (!own.has(line)) own.set(line, owner(line)); ranges.push({ start: off, end: off + len, line, owner: own.get(line) }); }
  // merge touching runs from the same line
  ranges.sort((a, c) => a.line - c.line || a.start - c.start);
  const merged = []; for (const r of ranges) { const l = merged[merged.length - 1]; if (l && l.line === r.line && r.start <= l.end + 16) { l.end = Math.max(l.end, r.end); l.bytes += r.end - r.start; } else merged.push({ ...r, bytes: r.end - r.start }); }
  merged.sort((a, c) => a.start - c.start);
  // overlaps: the same byte changed by two different lines (later write wins in the page)
  const overlaps = []; const seq = log.map(([off, len, line], i) => ({ off, end: off + len, line, i })).sort((a, c) => a.off - c.off);
  for (let i = 0; i < seq.length; i++) for (let j = i + 1; j < seq.length && seq[j].off < seq[i].end; j++) if (seq[j].line !== seq[i].line) {
    const [x, y] = seq[i].i < seq[j].i ? [seq[i], seq[j]] : [seq[j], seq[i]];
    overlaps.push({ start: Math.max(x.off, y.off), end: Math.min(x.end, y.end), first: { line: x.line, owner: own.get(x.line) }, then: { line: y.line, owner: own.get(y.line) } }); }
  const key = o => o.first.owner + ' | ' + o.then.owner; const groups = {};
  for (const o of overlaps) { const k = key(o); (groups[k] = groups[k] || { first: o.first, then: o.then, ranges: [] }).ranges.push([o.start, o.end]); }
  const out = { rom: path.basename(ROM), size: pages.length * 4096, pages, writes: log.length, ranges: merged.map(r => ({ start: '0x' + r.start.toString(16), end: '0x' + r.end.toString(16), bytes: r.bytes, line: r.line, owner: r.owner })), overlaps: Object.values(groups).map(g => ({ ...g, bytes: g.ranges.reduce((s, [a, c]) => s + c - a, 0), ranges: g.ranges.slice(0, 8).map(([a, c]) => '0x' + a.toString(16) + '-0x' + c.toString(16)) })) };
  fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
  console.log('writes', log.length, 'ranges', merged.length, 'overlap groups', out.overlaps.length);
  // must pass: every overlap has to sit inside a range in allow.json, each with the reason the later patch may replace
  // the earlier one. Anything else fails the run (exit 1), so a new patch can't quietly land on another feature's bytes.
  const allowFile = process.env.BM_ALLOW || path.join(__dirname, 'allow.json');
  const allow = fs.existsSync(allowFile) ? JSON.parse(fs.readFileSync(allowFile, 'utf8')).allow.map(a => { const [x, y] = a.at.split('-').map(v => parseInt(v, 16)); return { x, y, why: a.why }; }) : [];
  let bad = 0;
  for (const g of Object.values(groups)) {
    const loose = g.ranges.filter(([a, c]) => !allow.some(w => a >= w.x && c <= w.y));
    const why = [...new Set(g.ranges.map(([a, c]) => (allow.find(w => a >= w.x && c <= w.y) || {}).why).filter(Boolean))];
    console.log(loose.length ? 'OVERLAP (not explained)' : 'overlap ok', g.ranges.reduce((t, [a, c]) => t + c - a, 0), 'bytes:', g.first.owner, '(line ' + g.first.line + ')  then  ', g.then.owner, '(line ' + g.then.line + ')',
      (loose.length ? loose : g.ranges).slice(0, 3).map(([a, c]) => '0x' + a.toString(16) + '-0x' + c.toString(16)).join(' '), why.length ? '-- ' + why.join('; ') : '');
    if (loose.length) bad++; }
  console.log(bad ? bad + ' overlap group(s) not in allow.json: FAIL' : 'byte map: PASS');
  process.exit(bad ? 1 : 0);
})();
