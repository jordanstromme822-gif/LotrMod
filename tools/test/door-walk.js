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
const doors = JSON.parse(fs.readFileSync(process.env.DOORS || 'C:/Users/jorda/lotrmod-work/door-plan.json')).filter((d) => d.start && (!process.env.ONLY || process.env.ONLY.split(',').includes(d.from)));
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
  const results = [];
  for (const d of doors) {
    // test only: both heroes at full HP before each door (a long run through enemy land otherwise ends in a game over)
    await p.evaluate(() => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(); for (let i = 0; i < 2; i++) { const b = iw + 0x3C00 + i * 0x1AC; H[b + 0x17C] = H[b + 0xD0]; H[b + 0x17D] = H[b + 0xD1]; } }).catch(() => {});
    const t0 = Date.now(); const res = { to: d.to, door: d.from + '->' + (d.to || d.level), slot: d.slot, level: d.level, entry: d.entry };
    try {
      // CHAIN=1: when the last door led into this door's region, start from where it left the hero (no level change of ours)
      const chained = process.env.CHAIN && results.length && results[results.length - 1].result.startsWith('PASS') && results[results.length - 1].to === d.from;
      if (!chained) await travel(d.slot, d.via); let s = await settle(d.slot, 60000); res.chained = !!chained;
      if (!s || s.lv !== d.slot || s.st !== 1) { res.result = 'FAIL could not get into ' + d.from + ' ' + JSON.stringify(s); throw 0; }
      res.pickFrom = (await picks())[d.slot];
      const [bx, by, bw, bh] = d.door, cx = bx + bw / 2 | 0, cy = by + bh / 2 | 0;
      // the start, at least GAP px from the box along the walk (a warp closer than that touches the door at once)
      const back = (xy, gap) => { const [x, y] = xy; return d.key === 'ArrowLeft' ? [Math.max(x, bx + bw + gap), y] : d.key === 'ArrowRight' ? [Math.min(x, bx - gap), y] : d.key === 'ArrowUp' ? [x, Math.max(y, by + bh + gap)] : [x, Math.min(y, by - gap)]; };
      const near = (gap) => back(d.key === 'ArrowLeft' || d.key === 'ArrowRight' ? [d.key === 'ArrowLeft' ? 0 : 1e9, cy] : [cx, d.key === 'ArrowUp' ? 0 : 1e9], gap);
      let how = null;
      if (chained) { const from = (await heroes())[0]; if (await hold(d.key, d.slot, 12000)) { how = 'chain'; res.walkedFrom = from; } else res.stuck_chain = [from, (await heroes())[0]]; }
      if (!how) for (const [m, at, ms] of [...(d.moves || process.env.MOVES ? [['moves', () => d.start, 0]] : []), ['walk', (g) => back(d.start, g), 12000], ['near', near, 6000], ['diag', () => d.arr ? [d.arr[0], d.arr[1]] : d.start, 12000], ...['detour1', 'detour2', 'detour3', 'detour4'].map((m) => [m, () => d.start, 10000]), ['in', () => [cx, cy], 1500]]) {
        let xy, s1;
        for (const g of m === 'in' || m === 'diag' || m === 'moves' || m.startsWith('detour') ? [0] : [40, 80, 140]) {   // a warp that already sets the door off: start further back
          xy = at(g); await warp(xy[0], xy[1]); await sleep(700); s1 = await S();
          if (m === 'in' || s1.nx === d.slot) break;
          res['warp_hit_' + m + g] = xy; await settle(s1.nx, 60000); await travel(d.slot, d.via); await settle(d.slot, 60000);
        }
        if (m !== 'in' && s1.nx !== d.slot) continue;
        const before = (await heroes())[0];
        if (m === 'moves') {   // a route from the arrival: "Key[+Key]:ms;..." (the door's 'moves' in the plan, or env MOVES)
          await travel(d.slot, d.arr ? d.arr[2] : d.via); await settle(d.slot, 60000); const from = (await heroes())[0]; let ok = false; const trail = [from];
          for (const st of (d.moves || process.env.MOVES).split(';')) { const [ks, t] = st.split(':'); const keys = ks.split('+'); for (const k of keys.slice(1)) await p.keyboard.down(k); held2 = keys.slice(1).reduce((b, k) => b | { ArrowUp: 64, ArrowDown: 128, ArrowRight: 256, ArrowLeft: 512 }[k], 0); ok = await hold(keys[0], d.slot, +t); held2 = 0; for (const k of keys.slice(1)) await p.keyboard.up(k); if (ok) break; trail.push((await heroes())[0]); }
          if (ok) { how = m; res.walkedFrom = from; res.trail = trail; break; } res.stuck_moves = trail; await p.screenshot({ path: path.join(out, 'stuck-' + d.from + '-' + d.level + '-' + d.entry + '-moves.png') }); continue; }
        if (m.startsWith('detour')) {   // round something in the way: from the arrival, a step to one side, then on to the door
          const n = +m.slice(6), side = (d.key === 'ArrowLeft' || d.key === 'ArrowRight' ? ['ArrowDown', 'ArrowUp'] : ['ArrowRight', 'ArrowLeft'])[(n - 1) % 2], step = n <= 2 ? 1200 : 2600;
          await travel(d.slot, d.arr ? d.arr[2] : d.via); await settle(d.slot, 60000); const from = (await heroes())[0];
          let ok = await hold(side, d.slot, step); if (!ok) ok = await hold(d.key, d.slot, ms);
          if (ok) { how = m; res.walkedFrom = from; break; } res['stuck_' + m] = [from, (await heroes())[0]]; continue; }
        if (m === 'diag') { if (d.arr) { await travel(d.slot, d.arr[2]); await settle(d.slot, 60000); } const [hx, hy] = (await heroes())[0];   // from the arrival itself, both keys toward the box
          const keys = []; if (Math.abs(cx - hx) > bw / 2) keys.push(cx > hx ? 'ArrowRight' : 'ArrowLeft'); if (Math.abs(cy - hy) > bh / 2) keys.push(cy > hy ? 'ArrowDown' : 'ArrowUp');
          for (const k of keys.slice(1)) await p.keyboard.down(k); held2 = keys.slice(1).reduce((b, k) => b | { ArrowUp: 64, ArrowDown: 128, ArrowRight: 256, ArrowLeft: 512 }[k], 0); const ok = keys.length && await hold(keys[0], d.slot, ms); held2 = 0; for (const k of keys.slice(1)) await p.keyboard.up(k);
          if (ok) { how = m; res.walkedFrom = [hx, hy]; break; } res.stuck_diag = [[hx, hy], (await heroes())[0]]; await p.screenshot({ path: path.join(out, 'stuck-' + d.from + '-' + d.level + '-' + d.entry + '-diag.png') }); continue; }
        if (await hold(d.key, d.slot, ms)) { how = m; res.walkedFrom = before; break; }
        res['stuck_' + m] = [before, ...(await heroes())]; await p.screenshot({ path: path.join(out, 'stuck-' + d.from + '-' + d.level + '-' + d.entry + '-' + m + '.png') });
        const s2 = await S(); if (s2.lv !== d.slot) { await travel(d.slot, d.via); await settle(d.slot, 60000); }
      }
      if (!how) { res.result = 'FAIL no level change'; throw 0; }
      res.how = how;
      s = await settle(d.level, 60000);
      const hs = await heroes(); res.heroes = hs; res.pickTo = (await picks())[d.level]; res.ms = Date.now() - t0;
      const far = (h) => h && d.arrive ? Math.abs(h[0] - d.arrive[0]) + Math.abs(h[1] - d.arrive[1]) : 0;
      res.off = hs.map(far);
      const bad = [];
      if (!s || s.lv !== d.level || s.st !== 1) bad.push('arrived ' + JSON.stringify(s));
      if (d.arrive && far(hs[0]) > 64) bad.push('hero ' + far(hs[0]) + ' px from the arrival');
      if (P2 && d.arrive && (!hs[1] || far(hs[1]) > 96)) bad.push('P2 ' + (hs[1] ? far(hs[1]) + ' px from the arrival' : 'missing'));
      if (how === 'in') bad.push('only from inside the box');
      res.result = bad.length ? 'FAIL ' + bad.join('; ') : how === 'walk' ? 'PASS' : 'PASS (' + how + ')';
      if (process.env.PROBE) res.probe = await p.evaluate(fs.readFileSync(process.env.PROBE, 'utf8'));
      if (process.env.SHOTS) await p.screenshot({ path: path.join(out, d.from + '-' + d.level + '-' + d.entry + '.png') });
    } catch (e) { if (e !== 0) res.result = 'FAIL ' + (e && e.message || e); }
    log(res.result.padEnd(6).slice(0, 60), JSON.stringify(res));
    results.push(res);
    fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(results, null, 1));
  }
  log('done', results.filter((r) => r.result.startsWith('PASS')).length + '/' + results.length + ' passed');
  await b.close();
})();
