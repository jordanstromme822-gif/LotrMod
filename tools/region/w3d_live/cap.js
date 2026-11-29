const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const dir = process.argv[2], OUT = process.argv[3]; fs.mkdirSync(OUT, { recursive: true });
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') ? 'application/json' : f.endsWith('.webp') ? 'image/webp' : 'text/plain';
(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const ctx = await b.newContext({ viewport: { width: 844, height: 390 } });
  await ctx.route('https://site.test/**', async r => { const u = new URL(r.request().url()); let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html');
    try { await r.fulfill({ status: 200, body: fs.readFileSync(f), headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
  const p = await ctx.newPage();
  p.on('pageerror', e => console.log('pageerror', e.message));
  const sv = JSON.parse(fs.readFileSync(process.env.SAVE)); sv.at = Date.now();
  await p.addInitScript((sv) => { try { if (!sessionStorage.getItem('__init')) { localStorage.setItem('rotk-wide-sav', JSON.stringify(sv)); sessionStorage.setItem('__init', '1'); } } catch (e) {}
    // copy each frame after the mountain layer
    let orig = null; Object.defineProperty(window, '__mountains', { configurable: true, get() { return orig && ((u8, off, w, h) => { orig(u8, off, w, h); window.__fr = { d: u8.slice(off, off + w * h * 3), w, h, t: performance.now() }; }); }, set(v) { orig = v; } });
  }, sv);
  await p.goto('https://site.test/');
  await p.setInputFiles('#rom', process.env.ROM);
  await p.waitForFunction(() => !document.getElementById('play').disabled, null, { timeout: 180000 });
  await p.click('#play');
  await p.waitForFunction(() => window.__wideM && window.GbrHost && GbrHost.frames > 30, null, { timeout: 240000 });
  const t0 = Date.now(); let last = '';
  while (Date.now() - t0 < 600000) {
    const s = await p.evaluate(() => { const M = window.__wideM, H = M.HEAPU8, iw = M._rotk_iwram(); return { st: H[iw + 0x41B0], lv: H[iw + 0x4174] }; });
    const k = JSON.stringify(s); if (k !== last) { console.log(Math.round((Date.now() - t0) / 1000) + 's', k); last = k; }
    if (s.st === 1 && s.lv === 51) break;
    if (s.st !== 1) await p.keyboard.press('Enter');
    else await p.evaluate(() => { const M = window.__wideM, H8 = M.HEAPU8, iw = M._rotk_iwram(); const w32 = (o, v) => { for (let i = 0; i < 4; i++) H8[iw + o + i] = (v >>> (8 * i)) & 255; }; w32(0x41F8, 51); w32(0x41F4, 0); w32(0x41F0, 0x81); });
    await p.waitForTimeout(4000);
  }
  await p.waitForTimeout(10000);
  const pal = await p.evaluate(() => { const M = window.__wideM; const pa = M._rotk_pal(); return Array.from(new Uint16Array(M.HEAPU8.buffer, pa, 512)); });
  fs.writeFileSync(OUT + '/pal.json', JSON.stringify(pal));
  const spots = (process.env.SPOTS || '').split(';').filter(Boolean).map(s => s.split(',').map(Number));
  for (const [k, [x, y]] of spots.entries()) {
    await p.evaluate(([x, y]) => { const M = window.__wideM, iw = M._rotk_iwram(), ew = M._rotk_ewram(), H = M.HEAPU8; const r8 = a => a >= 0x03000000 ? H[iw + a - 0x03000000] : H[ew + a - 0x02000000]; const w8 = (a, v) => { if (a >= 0x03000000) H[iw + a - 0x03000000] = v; else H[ew + a - 0x02000000] = v; }; const r32 = a => (r8(a) | r8(a+1) << 8 | r8(a+2) << 16 | r8(a+3) << 24) >>> 0; const put = (o, x, y) => { for (const b of [0xac, 0xb4, 0xcc]) { w8(o+b+2, x & 255); w8(o+b+3, x >> 8); w8(o+b+6, y & 255); w8(o+b+7, y >> 8); } }; put(r32(0x03003c00 + (r8(0x03003f59) & 1) * 0x1ac), x, y); }, [x, y]);
    await p.waitForTimeout(+(process.env.WAIT || 15000));
    const fr = await p.evaluate(() => { const M = window.__wideM, iw = M._rotk_iwram(), H = M.HEAPU8; const r32 = a => (H[iw + a] | H[iw + a + 1] << 8 | H[iw + a + 2] << 16 | H[iw + a + 3] << 24); const f = window.__fr; if (!f) return null;
      const ex = r32(0x20F8) - ((f.w - 240) >> 1), ey = r32(0x20FC) - ((f.h - 160) >> 1); const dbg = window.__mountainsDbg && window.__mountainsDbg.info();
      let s = ''; for (let i = 0; i < f.d.length; i += 8192) s += String.fromCharCode.apply(null, f.d.subarray(i, i + 8192)); return { w: f.w, h: f.h, ex, ey, dbg, b64: btoa(s) }; });
    if (!fr) { console.log('no frame', k); continue; }
    fs.writeFileSync(OUT + '/f' + k + '.json', JSON.stringify(Object.assign({}, fr, { b64: undefined })));
    fs.writeFileSync(OUT + '/f' + k + '.rgb', Buffer.from(fr.b64, 'base64'));
    await p.screenshot({ path: OUT + '/s' + k + '.png' });
    console.log('spot', k, x, y, fr.w, fr.h, fr.ex, fr.ey, JSON.stringify(fr.dbg));
  }
  await b.close();
})();
