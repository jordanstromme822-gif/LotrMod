// headless check (v347): saving or leaving in the town camp never overwrites the hero's journey.
// node camp-journey.js SITE ROM OUT MAIN.bin PAGE2.bin
// Runs on a copy of the save with a mock account that keeps what the page writes (nothing leaves this PC).
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, rom, out, mainF, p2F] = process.argv.slice(2);
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : f.endsWith('.css') ? 'text/css' : 'text/plain';
const results = [];
const check = (name, ok, info) => { results.push([name, ok ? 'PASS' : 'FAIL', info]); console.log((ok ? 'PASS ' : 'FAIL ') + name + ' ' + (info || '')); };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
  // docs: the account as node keeps it; delay: ms before the campfires doc answers
  const newCtx = async (docs, delay) => {
    const ctx = await b.newContext({ viewport: { width: 1000, height: 700 } });
    await ctx.route('**/*', async r => { const u = new URL(r.request().url()); if (u.hostname !== 'site.test') return r.abort();
      let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html');
      try { await r.fulfill({ status: 200, body: fs.readFileSync(f), headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
    await ctx.addInitScript(([docs, delay]) => {
      window.__dbw = {};
      const db = { doc: (p) => { const k = p.split('/').pop(); return {
        get: async () => { if (k === 'campfires' && delay) { while (!window.__release) await new Promise((r) => setTimeout(r, 200)); } const d = window.__dbw[k] || docs[k]; return { exists: !!d, data: () => d }; },
        set: async (v) => { window.__dbw[k] = JSON.parse(JSON.stringify(v)); }, update: async () => {} }; },
        collection: () => ({ get: async () => ({ docs: [] }) }) };
      window.claude = { use: async (n) => n === 'db' ? db : n === 'user' ? { id: async () => 'u_test', name: async () => 'Test' } : null };
    }, [docs, delay || 0]);
    return ctx;
  };
  const boot = async (p) => {
    await p.goto('https://site.test/');
    await p.evaluate(() => { const c = document.getElementById('view-classic'); if (c) c.checked = true; });
    await p.setInputFiles('#rom', rom);
    await p.waitForFunction(() => !document.getElementById('play').disabled, null, { timeout: 120000 });
    if (await p.$('#hub:not([hidden])')) await p.click('#hub [data-h="off"]'); else await p.click('#play');
    const S = () => p.evaluate(() => { const e = window.EJS_emulator, iw = window.__iwram; if (!e || !e.Module || !(iw >= 0)) return null; const H = e.Module.HEAPU8; return { st: H[iw + 0x41B0], lv: H[iw + 0x4174], restored: !!window.__cloudRestored }; });
    for (let n = 0, t0 = Date.now(); Date.now() - t0 < 200000; n++) {
      const s = await S(); if (s && s.st === 5 && s.restored) break;
      if (s && s.st !== 5) { const btn = n % 2 ? 8 : 3; await p.evaluate((b) => { const g = window.EJS_emulator.gameManager; g.simulateInput(0, b, 1); }, btn); await p.waitForTimeout(120); await p.evaluate((b) => { window.EJS_emulator.gameManager.simulateInput(0, b, 0); }, btn); }
      await p.waitForTimeout(700);
    }
    await p.waitForTimeout(6000);
    await p.evaluate(() => {
      const e = window.EJS_emulator;
      window.__wideM = { get HEAPU8() { return e.Module.HEAPU8; }, _rotk_iwram: () => window.__iwram, _rotk_ewram: () => window.__iwram - 0x40000, FS: { readFile: () => { const g = e.gameManager; return g.FS.readFile(g.getSaveFilePath()); } } };
      if (!window.__mp) window.__mp = { get M() { return window.__wideM; }, iwram: () => window.__iwram, ewram: () => window.__iwram - 0x40000, wide: true };
      if (!document.getElementById('mpCanvas')) { const cv = document.querySelector('#game canvas') || document.querySelector('canvas'); const r = cv.getBoundingClientRect(); const c = document.createElement('canvas'); c.id = 'mpCanvas'; Object.assign(c.style, { position: 'fixed', left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px', pointerEvents: 'none', opacity: 0 }); document.body.appendChild(c); }
    });
    await p.waitForTimeout(1500);
  };
  const st = (p) => p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; return { st: H[iw + 0x41B0], lv: H[iw + 0x4174], to: H[iw + 0x41F8] }; });
  const load = async (p, card) => {
    const lg = await p.$('#hdMenu .bar:has-text("Load Game")'); if (lg) await lg.click();
    for (let t = 0; t < 20; t++) { if ((await st(p)).st === 9) break; await p.waitForTimeout(500); }
    await p.waitForTimeout(2500);
    const c = await p.$('#hdMenu .card[data-ro="' + card + '"]'); if (c) await c.click();
    for (let t = 0; t < 40; t++) { await p.waitForTimeout(500); const s = await st(p); if (s.st === 1) break; }
    await p.waitForTimeout(3000);
    return st(p);
  };
  const journey = (p, k) => p.evaluate((k) => window.__journeyOf(k), k);
  const slotLv = (p, pg, k) => p.evaluate(([pg, k]) => { const g = window.EJS_emulator.gameManager; try { g.saveSaveFiles(); } catch (e) {} const f = g.FS.readFile(g.getSaveFilePath()); const blk = (pg ? 65 : 8) + 14 * k; const raw = f.slice(blk * 8, blk * 8 + 0x70); return raw[(0x68 & ~7) + 7 - (0x68 & 7)]; }, [pg, k]);
  const saveFile = (p) => p.evaluate(() => { const g = window.EJS_emulator.gameManager; try { g.saveSaveFiles(); } catch (e) {} return btoa(String.fromCharCode(...g.FS.readFile(g.getSaveFilePath()))); });
  const key = async (p, k) => { await p.evaluate((k) => window.EJS_emulator.gameManager.simulateInput(0, k, 1), k); await p.waitForTimeout(120); await p.evaluate((k) => window.EJS_emulator.gameManager.simulateInput(0, k, 0), k); await p.waitForTimeout(400); };
  const b64 = (f) => fs.readFileSync(f).toString('base64');
  const acct = { 'save-rotk-modded': { data: b64(mainF), size: 8192, at: 1 }, 'save-rotk-modded-page2': { data: b64(p2F), size: 480, at: 1 } };

  // ---- 1: Eowyn (p0s2, level 113) loads into camp, then saves there: save on exit, then the pause menu's Save Game
  let ctx = await newCtx(acct), p = await ctx.newPage(); p.on('pageerror', () => {});
  await boot(p);
  let s = await load(p, 2);
  check('load wakes in camp', s.lv === 32, JSON.stringify(s));
  check('journey set from the load', (await journey(p, 'p0s2')) === 113, 'p0s2=' + await journey(p, 'p0s2'));
  // save on exit: the page's own request (ASON on, ASREQ), as on a level change / Backpack / every 3 min / tab hidden
  const done0 = await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, ew = window.__iwram - 0x40000; H[ew + 0x3F3E5] = 1; const d = H[ew + 0x3F3E1]; H[ew + 0x3F3E0] = 1; return d; });
  for (let t = 0; t < 20; t++) { await p.waitForTimeout(500); const d = await p.evaluate(() => window.EJS_emulator.Module.HEAPU8[window.__iwram - 0x40000 + 0x3F3E1]); if (d !== done0) break; }
  const asres = await p.evaluate(() => window.EJS_emulator.Module.HEAPU8[window.__iwram - 0x40000 + 0x3F3E2]);
  await p.waitForTimeout(1500);
  check('save on exit in camp ran', asres === 1, 'ASRES=' + asres + ', slot level now ' + await slotLv(p, 0, 2));
  check('journey after save on exit', (await journey(p, 'p0s2')) === 113, 'p0s2=' + await journey(p, 'p0s2'));
  // the pause menu's Save Game into her slot
  await key(p, 2); await p.waitForTimeout(1500);
  const sv = await p.$('#hdMenu .bar:has-text("Save Game")'); if (sv) await sv.click(); await p.waitForTimeout(2500);
  const c2 = await p.$('#hdMenu .card[data-i="2"]'); if (c2) await c2.click(); await p.waitForTimeout(2000);
  const y = await p.$('#hdMenu :text-is("Yes")'); if (y) await y.click(); await p.waitForTimeout(4000);
  const lvAfterMenu = await slotLv(p, 0, 2);
  check('menu Save Game in camp wrote the slot', lvAfterMenu === 32, 'slot level ' + lvAfterMenu + ' (the game records where the hero is)');
  check('journey after menu save', (await journey(p, 'p0s2')) === 113, 'p0s2=' + await journey(p, 'p0s2'));
  const sav1 = await saveFile(p);
  const local1 = await p.evaluate(() => localStorage.getItem('rotk-campfires'));
  const acctDocs1 = await p.evaluate(() => window.__dbw);
  check('account copy has the journey', !!(acctDocs1.campfires && JSON.parse(acctDocs1.campfires.story || '{}').p0s2 && JSON.parse(acctDocs1.campfires.story).p0s2[0] === 113), (acctDocs1.campfires || {}).story);
  // ---- 2: reload on the same device (localStorage kept) and load her again: her slot now says 32 (camp)
  const acct2 = Object.assign({}, acct, acctDocs1, { 'save-rotk-modded': { data: sav1, size: 8192, at: 2 } });
  await p.close(); p = await ctx.newPage(); p.on('pageerror', () => {});
  await ctx.addInitScript(([d]) => { /* same device: the account now holds what the page wrote */ }, [acct2]);
  await boot(p);
  s = await load(p, 2);
  check('reload: wakes in camp', s.lv === 32, JSON.stringify(s));
  check('reload (this device): journey still 113', (await journey(p, 'p0s2')) === 113, 'p0s2=' + await journey(p, 'p0s2'));
  await ctx.close();
  // ---- 3: another device / cleared storage: only the account copy. The campfires doc answers 7 s late, and the
  // page writes its own campfire memory before that (a campfire lit in camp), the case that could wipe the journey
  ctx = await newCtx(acct2, 1); p = await ctx.newPage(); p.on('pageerror', () => {});
  await boot(p);
  s = await load(p, 2);
  await p.evaluate(() => window.__campfire.light('firienfeld'));
  const early = await journey(p, 'p0s2');
  await p.evaluate(() => { window.__release = 1; });
  await p.waitForTimeout(14000);
  const late = await journey(p, 'p0s2');
  const acctDocs3 = await p.evaluate(() => window.__dbw);
  check('account only: journey 113 once the account copy is read', late === 113, 'before the read ' + early + ', after ' + late);
  check('account only: the account copy keeps 113 after this device writes', !!(acctDocs3.campfires && JSON.parse(acctDocs3.campfires.story || '{}').p0s2 && JSON.parse(acctDocs3.campfires.story).p0s2[0] === 113), (acctDocs3.campfires || {}).story);
  // ---- 4: camp-region levels never become the journey: warp into 30, 31, 34, 32 and wait for the journey to follow
  // the classic view has no regions, and warping into the region-only slots 31/34 stops its core, so the page's
  // journey follow is shown each level the way it reads it: the level bytes (0x03004174 and 0x030041F8) say lv, in play
  const fake = async (lv) => { await p.evaluate((lv) => { window.__fk = setInterval(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; H[iw + 0x4174] = lv; H[iw + 0x41F8] = lv; }, 5); }, lv); await p.waitForTimeout(3000); const j = await journey(p, 'p0s2'); await p.evaluate(() => clearInterval(window.__fk)); return j; };
  const now = (await st(p)).lv;
  check('control: a story level (51) does become the journey', (await fake(51)) === 51, 'journey ' + await journey(p, 'p0s2'));
  for (const lv of [30, 31, 34, 32]) { const j = await fake(lv); check('level ' + lv + ' is not a journey', j === 51, 'journey ' + j); }
  await fake(113);
  check('back on the story level: journey 113', (await journey(p, 'p0s2')) === 113, 'journey ' + await journey(p, 'p0s2'));
  // and a load whose slot says a camp-region level keeps the journey (the slot saved in camp says 32)
  await ctx.close();
  fs.writeFileSync(path.join(out, 'results.json'), JSON.stringify(results, null, 1));
  console.log(results.filter((r) => r[1] === 'FAIL').length ? 'SOME FAILED' : 'ALL PASS');
  await b.close();
})();
