// node tools/test/region-late.js <site> <shotprefix>  (DELAY=<ms> holds the R51data download; RELOAD=1 also reloads into the saved level 51). v281 test: the game holds at a warp into Isengard until the region data arrives.
// 1-player through the real menus: title -> Load Game -> first slot -> path screen -> level. Then: lock, a pause-menu
// save (Enter opens the pause menu), a level change save, and leaving (hidden) with the device copy check.
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const dir = process.argv[2], SHOT = process.argv[3];
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream';
let SAVE = JSON.parse(fs.readFileSync(process.env.SAVE || '/mnt/project-files/save-backups/save-backup-202611201056-before-gandalf-gear.json')); if (SAVE.data && typeof SAVE.data === 'object') SAVE = SAVE.data;
(async () => {
let T0 = Date.now();
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 844, height: 390 } });
  await ctx.route('https://site.test/**', async r => { const u = new URL(r.request().url()); let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html'); if (/R51data/.test(u.pathname)) { const d = +(process.env.DELAY || 0) - (Date.now() - T0); console.log('R51 asked', Math.round((Date.now() - T0) / 1000) + 's'); if (d > 0) await new Promise(ok => setTimeout(ok, d)); } try { await r.fulfill({ status: 200, body: fs.readFileSync(f), headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
  const p = await ctx.newPage();
  await p.addInitScript((sv) => { if (location.hostname !== 'site.test') return; if (!sessionStorage.getItem('__init')) { localStorage.setItem('rotk-wide-sav', JSON.stringify(Object.assign({}, sv, { at: Date.now() }))); sessionStorage.setItem('__init', '1'); } }, SAVE);
  p.on('pageerror', e => console.log('pageerror', e.message));
  const boot = async () => {
  await p.goto('https://site.test/'); await p.setInputFiles('#rom', process.env.ROM || '/tmp/rc/perf/orig.gba');
  await p.waitForFunction(() => !document.getElementById('play').disabled || (document.querySelector('#hub [data-h="off"]') && !document.querySelector('#hub [data-h="off"]').disabled), null, { timeout: 180000 });
  if (await p.$('#hub:not([hidden])')) await p.click('#hub [data-h="off"]'); else await p.click('#play');   // v345 hub: Play offline
  await p.waitForFunction(() => window.__wideM && window.GbrHost && GbrHost.frames > 30, null, { timeout: 180000 });
  const S = () => p.evaluate(() => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(), ew = M._rotk_ewram(); return { pend: H[iw + 0x41F0], st: H[iw + 0x41B0], sub: H[iw + 0x41C0], cur: H[iw + 0x41B8], lv: H[iw + 0x4174], lock: H[ew + 0x3FFF0], calls: [H[ew + 0x3F3E5], H[ew + 0x3F3E6], H[ew + 0x3F3E7]], as: [H[ew + 0x3F3E1], H[ew + 0x3F3E2], H[ew + 0x3F3E3]] }; });
  const tap = async (k) => { await p.keyboard.down(k); await p.waitForTimeout(400); await p.keyboard.up(k); };
  var last = '', t0 = Date.now();
  while (Date.now() - t0 < 300000) {
    const s = await S(); const k = JSON.stringify(s); if (k !== last) { console.log(Math.round((Date.now() - t0) / 1000) + 's', k); last = k; }
    if (s.st === 1) break;
    if (s.st === 5 && s.sub === 2) await tap(s.cur < 1 ? 'ArrowDown' : s.cur > 1 ? 'ArrowUp' : 'z');
    else if (s.st === 9 || s.st === 11 || s.st === 8) await tap('z');
    else if (s.st === 5) await tap('z');
    await p.waitForTimeout(1500);
  }
  };
  const S = () => p.evaluate(() => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(), ew = M._rotk_ewram(); return { pend: H[iw + 0x41F0], st: H[iw + 0x41B0], sub: H[iw + 0x41C0], cur: H[iw + 0x41B8], lv: H[iw + 0x4174], lock: H[ew + 0x3FFF0], as: [H[ew + 0x3F3E1], H[ew + 0x3F3E2], H[ew + 0x3F3E3]] }; });
  const tap = async (k) => { await p.keyboard.down(k); await p.waitForTimeout(400); await p.keyboard.up(k); };
  const R = () => p.evaluate(() => { const s = window.__regionsState, M = window.__wideM; return { got: s.got.map(Boolean), put: s.put.map(x => x === M), held: s.held && s.held.level, heldMs: Math.round(s.heldMs), banner: (document.getElementById('regionWait') || {}).textContent || '', paused: null }; });
  await boot();
  await p.waitForTimeout(4000); console.log('in play', JSON.stringify(await S()), JSON.stringify(await R()));
  await p.evaluate(() => { const M = window.__wideM, H8 = M.HEAPU8, iw = M._rotk_iwram(); const w32 = (o, v) => { for (let i = 0; i < 4; i++) H8[iw + o + i] = (v >>> (8 * i)) & 255; }; H8[iw + 0x3F68] = 0; H8[iw + 0x3F69] = 0; w32(0x41F8, 51); w32(0x41F4, 5); H8[iw + 0x41F0] = 0x81; });
  for (let i = 0; i < 12; i++) { await p.waitForTimeout(2000); console.log('warp', i, JSON.stringify(await S()), JSON.stringify(await R())); if (i === 2) await p.screenshot({ path: SHOT + '-wait.png' }); }
  await p.waitForTimeout(6000); console.log('after', JSON.stringify(await S()), JSON.stringify(await R())); await p.screenshot({ path: SHOT + '-in51.png' });
  await p.waitForTimeout(3000); console.log('saved', JSON.stringify(await p.evaluate(() => window.__autosave.last)));
  if (process.env.RELOAD) { await p.evaluate(() => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); });
    T0 = Date.now(); await p.reload(); await boot(); console.log('reload in play', JSON.stringify(await S()), JSON.stringify(await R()));
    for (let i = 0; i < 6; i++) { await p.waitForTimeout(3000); console.log('r', i, JSON.stringify(await S()), JSON.stringify(await R())); }
    await p.screenshot({ path: SHOT + '-reload.png' }); }
  await b.close();
})();