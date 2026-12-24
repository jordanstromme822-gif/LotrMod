// node tools/test/citadel-test.js SITE ROM SAVE OUT  (v351, 2026-12-24): Minas Tirith's citadel as three small regions
// (Court of Kings 63, Steward's Tomb 67, Denethor Fall 68; tools/region/citadel_gen.py), headless, P2=a,b for 2 players.
// 1. Each level by the game's own level change at each of its entries: in play, the map is the region's (its width in
//    cells at 0x03005878 is the region's, wider than the level's), the hero at the entry's spot. A picture of each.
// PLAIN=1 skips the width check (to run it on a build without these regions).
// The Tomb -> the Fall and the Fall -> the Court are story level changes (script op 19), covered by 1.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, rom, saveF, out] = process.argv.slice(2);   // see the header
const ROMB = fs.readFileSync(rom);
fs.mkdirSync(out, { recursive: true });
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
    const at = a => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r8 = a => a >= 0x03000000 ? H[iw + a - 0x03000000] : H[ew + a - 0x02000000]; const w8 = (a, v) => { if (a >= 0x03000000) H[iw + a - 0x03000000] = v; else H[ew + a - 0x02000000] = v; };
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
  const R_W = { 63: 38, 67: 30, 68: 20 }, ENTRIES = { 63: [[[944, 268], [976, 281]], [[24, 271], [25, 307]]], 67: [[[209, 292], [239, 296]]], 68: [[[121, 127], [140, 124]]] };   // per entry: player 1's spot, player 2's
  let ok = 0, n = 0;
  const wcell = () => p.evaluate(() => { const M = window.__wideM; return M.HEAPU8[M._rotk_iwram() + 0x5878]; });
  for (const lv of [67, 68, 63]) for (let e = ENTRIES[lv].length - 1; e >= 0; e--) {   // the Court last: its story scene ends the visit (a story screen) on its own
    n++; await travel(lv, e); const s = await settle(lv, 90000); const w = await wcell(), hs = await heroes(), at = ENTRIES[lv][e];
    const near = (h, a) => h && Math.abs(h[0] - a[0]) + Math.abs(h[1] - a[1]) < 96;
    const good = s && s.st === 1 && s.lv === lv && (process.env.PLAIN ? true : w === R_W[lv]) && near(hs[0], at[0]) && (!P2 || near(hs[1], at[1]));
    if (good) ok++;
    log(good ? 'PASS' : 'FAIL', 'arrive', lv, 'entry', e, 'width', w, 'want', R_W[lv], 'heroes', JSON.stringify(hs), 'spot', JSON.stringify(at), JSON.stringify(s));
    await p.screenshot({ path: path.join(out, 'lv' + lv + '-e' + e + '.png') });
  }
  // the Court's door to the Tomb (975, 245) is in its group 2, which the story spawns: not there on a plain visit (as in
  // the game), so it isn't walked here
  log('done', ok + '/' + n, 'passed');
  await b.close();
})();
