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

  const cards = (process.env.CARDS || '0,1,2,3,4,5').split(',').map(Number);
  for (const card of cards) {
    const ctx = await newCtx(acct), p = await ctx.newPage(); p.on('pageerror', () => {});
    await boot(p);
    await p.waitForTimeout(500);
    const s0 = await load(p, card);
    const info = async () => p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); return { st: H[iw+0x41B0], lv: H[iw+0x4174], variant: H[iw+0x3240], slot: H[iw+0x5834], hdr: H[iw+0x5630+0x70*H[iw+0x5834]+0x65]>>4&7 }; });
    console.log('card', card, 'loaded', JSON.stringify(s0), JSON.stringify(await info()));
    await p.evaluate(([v, e]) => { window.__variant = v; window.__entry = e; }, [process.env.VARIANT == null ? null : +process.env.VARIANT, +(process.env.ENTRY || 0)]);
    await p.evaluate((lv) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; const w32 = (o, v) => { for (let i = 0; i < 4; i++) H[iw + o + i] = (v >>> (8 * i)) & 255; }; H[iw + 0x3F68] = +(window.__entry || 0); if (window.__variant != null) H[iw + 0x3240] = window.__variant; w32(0x41F8, lv); w32(0x41F4, 0); w32(0x41F0, 0x81); }, +(process.env.LV || 53));
    for (let t = 0; t < 30; t++) { await p.waitForTimeout(1000); const s = await info(); if (s.st === 1 && s.lv === +(process.env.LV || 53)) break; }
    await p.waitForTimeout(+(process.env.HOLD || 8000));

    const recs = () => p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000;
      const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000;
      const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0;
      const p = r32(0x03003234), G = r16(p), out = [];
      for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); const o = r32(ra); const t = H[at(ra+8)];
        let live = null; if (o >> 24 === 2 || o >> 24 === 3) live = { kind: H[at(o)+0x61], x: r32(o+0xAC) >> 16, y: r32(o+0xB0) >> 16 };
        out.push([g, k, t.toString(16), r16(ra+12), r16(ra+14), live && live.kind, live && live.x, live && live.y]); } }
      const hp = r32(0x03003C00); return { hero: [r32(hp+0xAC)>>16, r32(hp+0xB0)>>16], vars: [H[iw+0x322C],H[iw+0x322D],H[iw+0x322E]], recs: out.filter(r => r[5] !== null || ['26','10','2d'].includes(r[2])) }; });
    console.log('card', card, 'in level', JSON.stringify(await info()), JSON.stringify(await recs()));
    await p.screenshot({ path: out + '/card' + card + '-a.png' });
    // walk toward Saruman's spot for a few seconds (up-right), then picture again
    const kd = async (k, ms) => { await p.evaluate((k) => window.EJS_emulator.gameManager.simulateInput(0, k, 1), k); await p.waitForTimeout(ms); await p.evaluate((k) => window.EJS_emulator.gameManager.simulateInput(0, k, 0), k); };
    const [tx, ty] = (process.env.TO || '560,300').split(',').map(Number);
    await p.evaluate(([x, y]) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); const ew = iw - 0x40000; const base = hp >= 0x03000000 ? iw + hp - 0x03000000 : ew + hp - 0x02000000; const w32 = (a, v) => { for (let i = 0; i < 4; i++) H[a + i] = (v >>> (8 * i)) & 255; }; w32(base + 0xAC, x << 16); w32(base + 0xB0, y << 16); }, [tx, ty]);
    for (let i = 0; i < 5; i++) { await p.waitForTimeout(4000); await kd(8, 150); await p.screenshot({ path: out + '/card' + card + '-s' + i + '.png' }); console.log('card', card, 'shot', i, JSON.stringify(await recs())); }
    if (process.env.HOPS) {
      for (const hop of process.env.HOPS.split(';')) {
        const [x, y] = hop.split(',').map(Number);
        await p.evaluate(([x, y]) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); const b = hp >= 0x03000000 ? iw + hp - 0x03000000 : ew + hp - 0x02000000; const w32 = (o, v) => { for (let i = 0; i < 4; i++) H[b + o + i] = (v >>> (8 * i)) & 255; }; w32(0xAC, x << 16); w32(0xB0, y << 16); }, [x, y]);
        for (let t = 0; t < 8; t++) { await p.waitForTimeout(1000); const s = await info(); console.log('card', card, 'hop', hop, t, JSON.stringify(s)); }
        await p.screenshot({ path: out + '/card' + card + '-hop-' + hop.replace(',', '_') + '.png' });
      }
      const r = await recs(); console.log('card', card, 'after hops', JSON.stringify(r).slice(0, 1500));
    }
    if (process.env.FIGHT) {
      const prog = () => p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; return Array.from(H.slice(iw + 0x3238, iw + 0x3240)).concat([H[iw+0x3240], H[iw+0x41B0], H[iw+0x4174], H[iw+0x41F8], H[iw+0x41BC], H[iw+0x41BD], H[iw+0x41F0], H[iw+0x41F4]]); });
      console.log('card', card, 'herodump', JSON.stringify(await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); const base = hp >= 0x03000000 ? iw + hp - 0x03000000 : ew + hp - 0x02000000; const o = []; for (let j = 0; j < 0x200; j += 2) o.push(H[base+j] | H[base+j+1] << 8); return { hp: hp.toString(16), o }; })));
      console.log('card', card, 'iwhp', JSON.stringify(await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram; const o = []; for (let j = 0x3000; j < 0x6000; j += 2) { const v = H[iw+j] | H[iw+j+1] << 8; if (v === 154 || v === 150) o.push([j.toString(16), v, H[iw+j-2] | H[iw+j-1] << 8, H[iw+j+2] | H[iw+j+3] << 8]); } return o; })));
      console.log('card', card, 'counters/variant/st/lv/to before', JSON.stringify(await prog()));
      if (process.env.KILLSTONES) { await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x2d) { const o = r32(ra); if (o >> 24 === 2 || o >> 24 === 3) { H[at(o + 0x5A)] = 0; H[at(o + 0x5B)] = 0; } } } } }); await p.waitForTimeout(3000); const st1 = await recs(); console.log('card', card, 'stones alive after kill', st1.recs.filter((x) => x[2] === '2d' && x[5] === 74).length); await p.screenshot({ path: out + '/card' + card + '-killstones.png' }); }
      if (process.env.STONES) {
        const st0 = await recs(); const stones = st0.recs.filter((x) => x[2] === '2d');
        const tp = (x, y) => p.evaluate(([x, y]) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); const base = hp >= 0x03000000 ? iw + hp - 0x03000000 : ew + hp - 0x02000000; const w32 = (a, v) => { for (let i = 0; i < 4; i++) H[a + i] = (v >>> (8 * i)) & 255; }; w32(base + 0xAC, x << 16); w32(base + 0xB0, y << 16); H[iw + 0x3D7C] = H[iw + 0x3CD0]; H[iw + 0x3D7D] = H[iw + 0x3CD1]; }, [x, y]);
        for (let pass = 0; pass < 6; pass++) for (const sx of stones) { for (const [dx, dy, key] of [[-22, 0, 7], [22, 0, 6], [0, -16, 5], [0, 16, 4], [-30, -8, 7], [30, 8, 6], [-14, 0, 7], [14, 0, 6]]) { const a = (await recs()).recs.find((r) => r[0] === sx[0] && r[1] === sx[1]); if (!a || a[5] !== 74) break; await tp(sx[3] + dx, sx[4] + dy); await p.waitForTimeout(120); await kd(key, 60); for (let k = 0; k < 4; k++) await kd(8, 150); } }
        const st1 = await recs(); console.log('card', card, 'stones left', JSON.stringify(st1.recs.filter((x) => x[2] === '2d' && x[5] === 74).map((x) => [x[3], x[4]])), 'of', stones.length, JSON.stringify(await prog()));
        await p.screenshot({ path: out + '/card' + card + '-stones.png' });
      }
      if (process.env.WALKFIGHT) {
        const st = () => p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; H[iw + 0x3D7C] = H[iw + 0x3CD0]; H[iw + 0x3D7D] = H[iw + 0x3CD1]; const hp = r32(0x03003C00); const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x26) { const o = r32(ra); if (o >> 24 !== 2 && o >> 24 !== 3) return null; return { hx: r32(hp+0xAC)>>16, hy: r32(hp+0xB0)>>16, sx: r32(o+0xAC)>>16, sy: r32(o+0xB0)>>16, hp: r16(o+0x5A), e8: r32(o+0xE8).toString(16), s62: H[at(o+0x62)], s69: H[at(o+0x69)], s63: H[at(o+0x63)] }; } } } return null; });
        const seen = new Set();
        for (let i = 0; i < +process.env.WALKFIGHT; i++) {
          const s = await st(); if (!s) { console.log('card', card, 'walk', i, 'gone'); break; }
          const key = s.e8 + '/' + s.s62 + '/' + s.s69 + '/' + s.s63; if (!seen.has(key) || i % 25 === 0) { seen.add(key); console.log('card', card, 'walk', i, JSON.stringify(s)); }
          const dx = s.sx - s.hx, dy = s.sy - s.hy;
          if (Math.abs(dx) > 30 || Math.abs(dy) > 26) { const k = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 7 : 6) : (dy > 0 ? 5 : 4); await kd(k, 180); }
          else { await kd(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 7 : 6) : (dy > 0 ? 5 : 4), 40); await kd(8, 120); await kd(8, 120); }
        }
        await p.screenshot({ path: out + '/card' + card + '-walkfight.png' });
      }
      for (let i = 0; i < +process.env.FIGHT; i++) {
        const r = await recs(); const sar = r.recs.find((x) => x[2] === '26');
        if (sar && sar[5] !== null) await p.evaluate(([x, y]) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const r32 = (o) => (H[iw+o]|H[iw+o+1]<<8|H[iw+o+2]<<16|H[iw+o+3]<<24)>>>0; const hp = r32(0x3C00); const base = hp >= 0x03000000 ? iw + hp - 0x03000000 : ew + hp - 0x02000000; const w32 = (a, v) => { for (let i = 0; i < 4; i++) H[a + i] = (v >>> (8 * i)) & 255; }; w32(base + 0xAC, (x - 24) << 16); w32(base + 0xB0, y << 16); H[iw + 0x3D7C] = H[iw + 0x3CD0]; H[iw + 0x3D7D] = H[iw + 0x3CD1]; }, [sar[6], sar[7]]);
        if (process.env.SARHP && sar && sar[5] !== null) await p.evaluate((v) => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x26) { const o = r32(ra); H[at(o + 0x5A)] = v; H[at(o + 0x5B)] = 0; } } } }, +process.env.SARHP);
        if (process.env.STONES && i === 0) await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; window.__stones = []; const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x2d) window.__stones.push([r16(ra+12), r16(ra+14)]); } } });
        await kd(7, 60); for (let k = 0; k < 6; k++) await kd(8, 120);
        if (process.env.DUMP && i % 3 === 0) console.log('card', card, 'objdump', i, JSON.stringify(await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x26) { const o = r32(ra); if (o >> 24 !== 2 && o >> 24 !== 3) return null; const out = []; for (let j = 0; j < 0x100; j += 2) out.push(r16(o + j)); return out; } } } return null; })));
        if (i % 10 === 0) { console.log('card', card, 'fight', i, JSON.stringify(sar), JSON.stringify(await prog()), 'sarHP', await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, iw = window.__iwram, ew = iw - 0x40000; const at = (a) => a >= 0x03000000 ? iw + a - 0x03000000 : ew + a - 0x02000000; const r16 = (a) => H[at(a)] | H[at(a)+1] << 8, r32 = (a) => (r16(a) | r16(a+2) << 16) >>> 0; const p = r32(0x03003234), G = r16(p); for (let g = 0; g < G; g++) { const gb = p + r16(p + 2 + 2*g), m = H[at(gb)]; for (let k = 0; k < m; k++) { const ra = gb + r16(gb + 2 + 2*k); if (H[at(ra+8)] === 0x26) { const o = r32(ra); if (o >> 24 === 2 || o >> 24 === 3) return r16(o + 0x5A); } } } return null; })); await p.screenshot({ path: out + '/card' + card + '-f' + i + '.png' }); }
        const pr = await prog(); if (pr[9] !== 1 || pr[10] !== 53) { console.log('card', card, 'left fight', i, JSON.stringify(pr)); break; }
      }
      if (process.env.SAVEDIFF) {
        await p.waitForTimeout(10000);
        await p.evaluate(() => { const H = window.EJS_emulator.Module.HEAPU8, ew = window.__iwram - 0x40000; H[ew + 0x3F3E5] = 1; H[ew + 0x3F3E0] = 1; });
        await p.waitForTimeout(6000);
        const b64s = await saveFile(p); fs.writeFileSync(out + '/after-defeat-card' + card + '.sav', Buffer.from(b64s, 'base64'));
        console.log('card', card, 'saved', JSON.stringify(await prog()));
      }
      await p.waitForTimeout(8000); console.log('card', card, 'end', JSON.stringify(await prog())); await p.screenshot({ path: out + '/card' + card + '-end.png' });
    }
    console.log('card', card, 'after walk', JSON.stringify(await info()));
    await ctx.close();
  }
  await b.close();
})();
