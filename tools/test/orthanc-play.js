// node tools/test/orthanc-play.js <siteDir> <rom> <saveJson> <outDir>  -- the Orthanc interior region in the wide view,
// headless (v348, 2026-12-23): the Tower Levels and the hall load (slot 57, alias 53) and can be walked in, the window
// bands' watcher lights the floors the party has climbed past and the hall on the way down to level 55, and Isengard's
// tower shows them (pictures). P2=a,b for 2 players. Same page set-up as door-walk.js; nothing leaves this PC.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, rom, saveF, out] = process.argv.slice(2);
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
  for (let t0 = Date.now(); Date.now() - t0 < 240000;) { const s = await S(); if (s.st === 1 && !s.load) break; if (!P2 && s.st !== 1) await p.keyboard.press('Enter'); await sleep(2500); }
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
  const hold = async (key, lv, ms) => { await p.keyboard.down(key); await sleep(150);
    const r = await p.evaluate(([lv, n]) => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(); for (let k = 0; k < n; k++) { window.__toff += 16.743; M._rotk_bg_tick(); if (H[iw + 0x41F8] !== lv || H[iw + 0x41B0] !== 1) return k; } return -1; }, [lv, Math.round(ms * 0.06)]);
    await p.keyboard.up(key); return r >= 0; };
  const shot = (n) => p.screenshot({ path: path.join(out, n + '.png') });
  const lit = () => p.evaluate(() => window.__orthancLit ? window.__orthancLit() : null);
  const check = (name, ok, info) => log((ok ? 'PASS ' : 'FAIL ') + name + ' ' + JSON.stringify(info || ''));
  let s, hs; if (!process.env.DEFEATONLY) {
  // 1 the Tower Levels at the Tower Door arrival (entry 0)
  await travel(57, 0); s = await settle(57, 90000); hs = await heroes();
  check('tower levels load', s && s.lv === 57 && s.st === 1, { s, hs }); await shot('57-room1');
  const h0 = hs[0]; await hold('ArrowRight', 57, 1500); const h1 = (await heroes())[0];
  check('hero walks in room 1', h1 && h0 && (h1[0] !== h0[0] || h1[1] !== h0[1]), { h0, h1 });
  if (P2) check('P2 in room 1', hs[1] && Math.abs(hs[1][0] - h0[0]) + Math.abs(hs[1][1] - h0[1]) < 200, hs);
  check('nothing lit yet', (await lit()) === 0, await lit());
  // 2 the watcher: a hero in room 2 clears room 1, in room 4 clears 1-3
  await warp(700, h0[1]); await sleep(1500); check('room 1 lit from room 2', (await lit()) === 1, await lit());
  await warp(1800, h0[1]); await sleep(1500); check('rooms 1-3 lit from room 4', (await lit()) === 7, await lit()); await shot('57-room4');
  // 3 the hall (alias slot 53, its entry 0)
  await travel(53, 0); s = await settle(53, 90000); hs = await heroes();
  check('hall loads', s && s.lv === 53 && s.st === 1, { s, hs, variant: await p.evaluate(() => window.__wideM.HEAPU8[window.__wideM._rotk_iwram() + 0x3240]) }); await shot('53-hall');
  const g0 = hs[0]; await hold('ArrowDown', 53, 1500); const g1 = (await heroes())[0]; check('hero walks in the hall', g1 && (g1[0] !== g0[0] || g1[1] !== g0[1]), { g0, g1 });
  check('hall still dark', ((await lit()) & 16) === 0, await lit());
  }
  // 4 Saruman's defeat (his HP written to 0, as orthanc-look.js SARHP): the defeat guard (the hall's script 13) keeps the
  // story for every hero but Aragorn's part (variant 2): op 19 down to level 55 entry 1, the variant as it was; the hall lights
  const onCores = async (f) => { if (!P2) return f(); let r; for (const c of [1, 0]) { await p.evaluate((c) => { window.__core = c; }, c); r = await f(); } await p.evaluate(() => { window.__core = null; }); return r; };
  const kill = () => onCores(() => kill1());
  const kill1 = () => p.evaluate(new Function(R + `const q = r32(0x03003234), G = r16(q); let n = 0; const kinds = [];
    for (let g = 0; g < G; g++) { const gb = q + r16(q + 2 + 2 * g), m = r8(gb); for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2 * k);
      kinds.push(r8(ra + 8).toString(16) + '@' + (r32(ra) >>> 0).toString(16));
      if (r8(ra + 8) === 0x26) { const o = r32(ra); if (o >>> 24 === 2 || o >>> 24 === 3) { if (!window.__sarFind) { w8(o + 0x5A, 0); w8(o + 0x5B, 0); } if (window.__sarDie) { w8(o + 0x62, 6); w8(o + 0x64, r8(o + 0x64) | 2); } n++;   /* as 0x08011330 does at 0 HP */ } } } } return n || [q.toString(16), G, kinds.join(' ')];`));
  const variant = () => p.evaluate(new Function(R + 'return r8(0x03003240);'));
  const run = (lv, frames) => p.evaluate(([lv, n]) => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(); const T = window.__msgT || (window.__msgT = {});
    for (let k = 0; k < n; k++) { window.__toff += 16.743; M._rotk_bg_tick(); if (window.__msgOn) { const t = H[iw + 0x6D14].toString(16) + '/' + H[iw + 0x6D16].toString(16); T[t] = (T[t] || 0) + 1; } if (H[iw + 0x41F8] !== lv) return k; } return -1; }, [lv, frames]);
  const msgs = async (on) => p.evaluate((on) => { const r = window.__msgT; window.__msgT = {}; window.__msgOn = on; return r; }, on);
  const defeat = async (name, want) => {
    await p.evaluate(() => { window.__sarFind = 1; }); const v0 = await variant(); let n = await kill();
    // he comes out when a hero crosses the trigger zone at 372, 599-667 (record 0x05, group 5): walk across it from the west
    for (let t = 0; t < 3 && !(n > 0 && n < 99); t++) { await warp(320, 630 + 10 * t); await hold('ArrowRight', 53, 1500);
      for (let w = 0; w < 20 && (await S()).st !== 1; w++) await run(53, 120);   // a talk scene: let it play
      n = await kill(); }
    if (process.env.DBG) for (let t = 0; t < 5; t++) { await run(53, 60); log('  alive ' + JSON.stringify(await p.evaluate(new Function(R + `const q = r32(0x03003234), G = r16(q), o = [];
        for (let g = 0; g < G; g++) { const gb = q + r16(q + 2 + 2 * g), m = r8(gb); for (let j = 0; j < m; j++) { const ra = gb + r16(gb + 2 + 2 * j);
          if (r8(ra + 8) === 0x26) { const b = r32(ra); o.push(b ? [r16(b + 0x5A), r8(b + 0x62), r16(b + 0xAE), r16(b + 0xB2), r32(b + 0x14).toString(16), r32(b + 0x18).toString(16), r32(b + 0xE8).toString(16)] : null); } } }
        return { o, me: pos(hero(me)), p2: pos(hero(me ^ 1)) };`)))); }
    await p.evaluate(() => { window.__sarFind = 0; }); if (n > 0 && n < 99) n = await kill();
    if (process.env.MSG) { await msgs(1); await run(53, 300); log('  msgs alive ' + JSON.stringify(await msgs(1))); }
    if (!(n > 0 && n < 99)) log('saruman not out ' + JSON.stringify(n).slice(-300)); await p.evaluate(() => { window.__sarDie = 1; }); await kill(); await p.evaluate(() => { window.__sarDie = 0; }); if (process.env.MSG) await msgs(1); let k = -1; for (let t = 0; t < 15 && k < 0; t++) { const r = await run(53, 120); if (r >= 0) k = t * 120 + r;
      if (process.env.DBG) for (const c of (P2 ? [0, 1] : [null])) { await p.evaluate((c) => { window.__core = c; }, c); log('  sar core ' + c + ' ' + JSON.stringify(await p.evaluate(new Function(R + `const q = r32(0x03003234), G = r16(q), o = [];
        for (let g = 0; g < G; g++) { const gb = q + r16(q + 2 + 2 * g), m = r8(gb); for (let j = 0; j < m; j++) { const ra = gb + r16(gb + 2 + 2 * j);
          if (r8(ra + 8) === 0x26) { const b = r32(ra); o.push([g, j, b.toString(16), b ? [r16(b + 0x5A), r8(b + 0x62), r8(b + 0x64), r8(b + 0x61), r16(b + 0xAE), r16(b + 0xB2)] : null, [r8(ra + 9), r8(ra + 10)]]); } } }
        return { o, nx: r8(0x030041F8), st: r8(0x030041B0), f: r32(0x03000000 + 0x4194) };`)))); } await p.evaluate(() => { window.__core = null; }); } if (process.env.MSG) log('  msgs dying ' + JSON.stringify(await msgs(0))); s = await settle(55, 90000);
    const v1 = await variant(); const arr = await p.evaluate(() => window.__wideM.HEAPU8[window.__wideM._rotk_iwram() + 0x3F68]);
    check(name, n > 0 && n < 99 && k >= 0 && s && s.lv === 55 && v1 === want(v0), { killed: n, frames: k, s, v0, v1, arrival: arr }); await shot('55-' + name.replace(/\W+/g, '-'));
  };
    // Eowyn's part 1 (variant 4) has him: the guard keeps variant 4
  await onCores(() => p.evaluate(new Function(R + 'w8(0x03003240, 4);'))); await travel(53, 0); s = await settle(53, 90000);
  await defeat('defeat keeps the story (variant 4)', (v0) => v0);
  check('hall lit', ((await lit()) & 16) === 16, await lit());
  // Aragorn's part: variant 2 gets the game's own ending (variant 3)
  await onCores(() => p.evaluate(new Function(R + 'w8(0x03003240, 2);'))); await travel(53, 0); s = await settle(53, 90000);
  check('hall as Aragorn (variant 2)', s && s.lv === 53 && (await variant()) === 2, { s, v: await variant() });
  await defeat('defeat in Aragorn part runs the ending', () => 3);
  // 5 Isengard, in front of the tower: the lit bands on it
  await travel(51, 4); s = await settle(51, 90000); check('isengard', s && s.lv === 51, s);
  for (const y of [10150, 9950, 9800]) { await warp(5736, y); await sleep(3000);   // the camera on the tower (the horns layer, 656 x 576 from 5408, 9696)
    log('tower at y ' + y + ' ' + JSON.stringify(await p.evaluate(() => window.__orthancDbg && window.__orthancDbg.info()))); await shot('51-tower-' + y); }
  log('done'); await b.close();
})();
