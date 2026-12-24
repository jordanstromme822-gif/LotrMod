// node tools/test/door-walk.js <siteDir> <rom> <saveJson> <outDir>  -- walks every door between regions in the real
// Play Room page (wide view), headless (2026-12-23, plan Phase 2 "Step 4"). The door list is tools/test/door-plan.py's
// (DOORS=<json>, default C:/Users/jorda/lotrmod-work/door-plan.json). For each door: the game's own door-style level
// change into the door's region (its arrival 'via'), the hero (both heroes in 2P) put at 'start', the arrow key held
// until the game heads for another level, then the arrival checked: the level, the region the page picked for it, and
// how far each hero stands from the arrival spot pack.py gave that entry. If the walk doesn't reach the door, the
// hero is put 12 px outside the box and walks again ('near'); the last try puts the hero in the box ('in': the door
// works but its approach doesn't, a FAIL to look at).
// Env: P2=a,b  2 players (save slots a and b), else 1 player through the title menu (Load Game, first slot)
//      ONLY=name,name  only doors from these regions      SHOTS=1  a picture after each arrival
// The save is a copy in the headless page's own storage; nothing leaves this PC.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, rom, saveF, out] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const LEVELS = (process.env.LEVELS || '51').split(',').map(Number);
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : f.endsWith('.css') ? 'text/css' : 'text/plain';
const log = (...a) => { const t = a.join(' '); console.log(t); fs.appendFileSync(path.join(out, 'log.txt'), t + '\n'); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 844, height: 390 } });
  await ctx.route('**/*', async r => { const u = new URL(r.request().url()); if (u.hostname !== 'site.test') return r.abort();
    let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html');
    try { await r.fulfill({ status: 200, body: fs.readFileSync(f), headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
  const sv = JSON.parse(fs.readFileSync(saveF)); const save = typeof sv.data === 'string' ? JSON.parse(sv.data) : sv.data || sv;
  const P2 = process.env.P2;
  await ctx.addInitScript(([save, p2]) => {
    if (location.hostname !== 'site.test') return;
    try { if (!sessionStorage.getItem('__init')) { localStorage.setItem('rotk-wide-sav', JSON.stringify(save)); if (p2) { const [a, c] = p2.split(','); sessionStorage.setItem('rotk-p2', JSON.stringify({ p1: +a, p2: +c, level: 51 })); } sessionStorage.setItem('__init', '1'); } } catch (e) {}
    const db = { doc: () => ({ get: async () => ({ exists: false, data: () => null }), set: async () => {}, update: async () => {} }), collection: () => ({ get: async () => ({ docs: [] }) }) };
    window.claude = { use: async (n) => n === 'db' ? db : n === 'user' ? { id: async () => 'u_test', name: async () => 'Test' } : null };
  }, [save, P2 || '']);
  const p = await ctx.newPage(); await p.addInitScript(() => { const pn = performance.now.bind(performance); window.__toff = 0; performance.now = () => pn() + window.__toff; });
  p.on('response', r => { if (r.status() === 404) log('404', r.url().slice(0, 120)); });
  p.on('pageerror', e => log('pageerror', e.message));
  p.on('console', m => { const t = m.text(); if (/error|fail|couldn/i.test(t) && !/GL Driver|GPU stall|Failed to load resource/.test(t)) log('console', t.slice(0, 200)); });
  await p.goto('https://site.test/');
  await p.setInputFiles('#rom', rom);
  await p.waitForFunction(() => !document.getElementById('play').disabled || (document.querySelector('#hub [data-h="off"]') && !document.querySelector('#hub [data-h="off"]').disabled), null, { timeout: 180000 });
  if (await p.$('#hub:not([hidden])')) await p.click('#hub [data-h="off"]'); else await p.click('#play');
  await p.waitForFunction(() => window.__wideM && window.GbrHost && GbrHost.frames > 30, null, { timeout: 240000 });
  const S = () => p.evaluate(() => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(); const el = document.getElementById('p2Load'); const rs = window.__regionsState;
    return { st: H[iw + 0x41B0], lv: H[iw + 0x4174], nx: H[iw + 0x41F8], load: !!(el && !el.hidden), held: !!(rs && rs.held), link: !!(M._rotk_link_on && M._rotk_link_on()) }; });
  // boot: 1P through the title menu (Enter: Load Game, first slot); 2P starts linked in its level
  for (let t0 = Date.now(); Date.now() - t0 < (P2 ? 480000 : 240000);) { const s = await S(); if (s.st === 1 && !s.load && (!P2 || s.link)) break; if (!P2 && s.st !== 1) await p.keyboard.press('Enter'); await sleep(2500); }
  log('booted', JSON.stringify(await S()));
  const R = `const M = window.__wideM, lk = window.__core != null && M._rotk_link_iwram, iw = lk ? M._rotk_link_iwram(window.__core) : M._rotk_iwram(), ew = lk ? M._rotk_link_ewram(window.__core) : M._rotk_ewram(), H = M.HEAPU8;
    const r8 = a => a >= 0x03000000 ? H[iw + a - 0x03000000] : H[ew + a - 0x02000000]; const w8 = (a, v) => { if (a >= 0x03000000) H[iw + a - 0x03000000] = v; else H[ew + a - 0x02000000] = v; };
    const r16 = a => r8(a) | r8(a+1) << 8; const r32 = a => (r8(a) | r8(a+1) << 8 | r8(a+2) << 16 | r8(a+3) << 24) >>> 0;
    const me = r8(0x03003f59) & 1; const hero = (i) => { const o = r32(0x03003c00 + i * 0x1ac); return o >>> 24 === 2 ? o : 0; };
    const put = (o, x, y) => { for (const b of [0xac, 0xb4, 0xcc]) { w8(o+b+2, x & 255); w8(o+b+3, x >> 8); w8(o+b+6, y & 255); w8(o+b+7, y >> 8); } };
    const pos = (o) => o ? [r16(o+0xae), r16(o+0xb2)] : null;`;
  const heroes = () => p.evaluate(new Function(R + 'return [pos(hero(me)), pos(hero(me ^ 1))];'));
  // 2 players: a warp goes into both games (see travel)
  const warp = async (x, y) => { if (!P2) return warp1(x, y); for (const c of [1, 0]) { await p.evaluate((c) => { window.__core = c; }, c); await warp1(x, y); } await p.evaluate(() => { window.__core = null; }); };
  const warp1 = (x, y) => p.evaluate(new Function('xy', R + `const [x, y] = xy; put(hero(0), x, y); const o2 = hero(1); if (o2) put(o2, x + (${'xy[2]'} || 0), y + (xy[3] || 0));
      // a warp leaves an object 90 px in front of the hero that blocks walking (test only): move it away
      const hx = x, hy = y; for (let a = 0x02000000; a < 0x02040000 - 0xb4; a += 4) { if (a === hero(0) || a === hero(1)) continue; const dx = r16(a+0xae) - hx, dy = r16(a+0xb2) - hy;
        if ((dx === 0 && Math.abs(dy) === 90) || (dy === 0 && Math.abs(dx) === 90)) { const y2 = hy - 2 * dy, x2 = hx - 2 * dx; w8(a+0xae, x2 & 255); w8(a+0xaf, x2 >> 8); w8(a+0xb2, y2 & 255); w8(a+0xb3, y2 >> 8); } }`), [x, y, 0, 0]);
  // 2 players: the link engine runs two games (one per player), and a door moves both; a level change written into one
  // only leaves the other behind (it froze Saruman's defeat in the test, which waits for the other game)
  const travel = (lv, entry) => p.evaluate(([lv, entry, two]) => { const M = window.__wideM, H8 = M.HEAPU8; for (const iw of (two && M._rotk_link_iwram ? [M._rotk_link_iwram(0), M._rotk_link_iwram(1)] : [M._rotk_iwram()])) { const w32 = (o, v) => { for (let i = 0; i < 4; i++) H8[iw + o + i] = (v >>> (8 * i)) & 255; };
    H8[iw + 0x3F68] = entry; H8[iw + 0x3F69] = entry; w32(0x41F8, lv); w32(0x41F4, 0); w32(0x41F0, 0x81); } }, [lv, entry, !!P2]);
  const settle = async (lv, ms) => { const t0 = Date.now(); let s; while (Date.now() - t0 < ms) { s = await S(); if (s.st === 1 && s.lv === lv && s.nx === lv && !s.load && !s.held) { await sleep(2500); return s; } await sleep(500); } return s; };
  const picks = () => p.evaluate(() => { try { return JSON.parse(localStorage.getItem('rotk-slot-pick') || '{}'); } catch (e) { return {}; } });
  // hold the key until the game heads for another level (or ms pass)
  // hold the key until the game heads for another level, or ms of game time pass: the game's frames are run from here
  // (the engine's own tick, as region-walk.js TURBO does), so a slow headless browser walks as far as a real one
  let held2 = 0;   // P2's bits for keys held around a hold (diagonals and moves)
  const hold = async (key, lv, ms) => { await p.keyboard.down(key); await sleep(150);
    // 2 players: P2 is the page's own follower (012's loop, every 8 ms in play). The test runs the frames itself, so it
    // runs the follower after each frame too (window.__p2Tick runs it while the page reads as hidden).
    const r = await p.evaluate(([lv, n, two]) => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram();
      const vd = Object.getOwnPropertyDescriptor(Document.prototype, 'visibilityState');
      if (two) Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' });
      try { for (let k = 0; k < n; k++) { window.__toff += 16.743; M._rotk_bg_tick(); if (two && window.__p2Tick) window.__p2Tick();
        if (H[iw + 0x41F8] !== lv || H[iw + 0x41B0] !== 1) return k; } return -1; }
      finally { if (two) delete document.visibilityState; } }, [lv, Math.round(ms * 0.06), !!P2]);
    await p.keyboard.up(key); return r >= 0; };
  // Which enemy kinds each region spawns (Phase 4 item 3 survey, 2026-12-24): for each level, the hero is put on every
  // record that is not a door (the game spawns records near the hero), a few frames run, and the record's object
  // pointer gives the object; its kind is at +0x61 (as tools/storymap/kinds.py read it under mGBA).
  const ROMB = fs.readFileSync(rom); const stats = []; for (let k = 0; k < 83; k++) { const o = 0x57518 + k * 20; stats.push([ROMB.readUInt16LE(o + 6), ROMB.readUInt16LE(o + 8)]); }
  await p.evaluate((st) => { window.__romStats = st; }, stats);
  const res = {}, shot = {};
  for (const lv of LEVELS) {
    await travel(lv, 0); const s = await settle(lv, 90000);
    if (!s || s.lv !== lv) { log('level', lv, 'did not load', JSON.stringify(s)); continue; }
    if (process.env.SHOTONLY) { await p.screenshot({ path: path.join(out, 'level-' + lv + '.png') }); log('level', lv, 'shot'); continue; }
    const recs = await p.evaluate(new Function(R + `const p = r32(0x03003234), G = r16(p), out = [];
      for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2 * g), m = r16(gb); for (let k = 0; k < m; k++) { const a = gb + r16(gb + 2 + 2 * k); out.push([a, r8(a + 8), r16(a + 12), r16(a + 14), r8(a + 16)]); } }
      return out;`));
    if (process.env.DUMPREC) { const want = process.env.DUMPREC.split(','); for (const [a, t, x, y, g16] of recs) if (want.includes(t.toString(16) + '/' + g16)) log('rec', lv, t.toString(16) + '/' + g16, x, y, '0x' + a.toString(16)); continue; }
    const kinds = {}, live = {}; let n = 0;
    for (const [a, t, x, y, g16] of recs) {
      if (t === 3 || t === 0x11 || t === 0x12) continue;
      const k = await p.evaluate(new Function('arg', R + `const [a, x, y] = arg; const h = hero(0); if (!h) return -2;
        for (let f = 0; f < 24; f++) { put(h, x + 30, y); w8(h + 0x17C, r8(h + 0xD0)); w8(h + 0x17D, r8(h + 0xD1)); window.__toff += 16.743; M._rotk_bg_tick(); }
        const o = r32(a); const seen = [];
        // every live enemy object near the hero (the spawners' too): a ROM routine at +0x14, a kind with experience,
        // hit points 1..its kind's
        const RS = window.__romStats; for (let b = 0x02000000; b < 0x02040000 - 0x180; b += 4) { const fn = r32(b + 0x14); if ((fn & 0xff000001) !== 0x08000001) continue;
          const kd = r8(b + 0x61); if (kd >= 83 || !RS[kd] || !RS[kd][1]) continue; const hp = r16(b + 0x5A); if (hp < 1 || hp > RS[kd][0]) continue;
          const bx = r16(b + 0xae), by = r16(b + 0xb2); if (Math.abs(bx - x) > 400 || Math.abs(by - y) > 400) continue; seen.push([b, kd]); }
        return [o >>> 24 === 2 ? r8(o + 0x61) : -1, seen];`), [a, x, y]);
      const [k0, seen] = k; for (const [b, kd] of seen) { live[b + ':' + kd] = kd;
        // SHOTS=1: one picture per kind, the first time it is seen (to tell the kinds apart)
        if (process.env.SHOTS && !shot[kd]) { shot[kd] = 1; await p.screenshot({ path: path.join(out, 'kind-' + kd + '-L' + lv + '.png') }); } }
      if (process.env.ALIVEXY && k0 >= 0 && (process.env.ALIVEXY === 'all' || process.env.ALIVEXY.split(',').includes(t.toString(16) + '/' + g16))) log('alive', lv, t.toString(16) + '/' + g16, x, y, 'kind', k0);
      n++; if (k0 >= 0) { const key = t.toString(16) + '/' + g16; (kinds[key] = kinds[key] || {}); kinds[key][k0] = (kinds[key][k0] || 0) + 1; }
    }
    const lk = {}; for (const kd of Object.values(live)) lk[kd] = (lk[kd] || 0) + 1;
    res[lv] = { records: kinds, live: lk }; log('level', lv, 'records', recs.length, 'tried', n, 'live', JSON.stringify(lk));
    fs.writeFileSync(path.join(out, 'kinds.json'), JSON.stringify(res, null, 1));
  }
  await b.close();
})();
