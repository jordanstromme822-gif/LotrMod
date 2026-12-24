// Dumps the page ROM (window.__romFull after the page's own ROM steps, with the wide view's two PC patches) for an
// engine build. node dump-rom.js SITE ROM OUT.gba   (the dump stays on this PC)
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
const [dir, rom, outF] = process.argv.slice(2);
const mime = f => f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.png') ? 'image/png' : f.endsWith('.json') ? 'application/json' : 'application/octet-stream';
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext();
  await ctx.route('**/*', async r => { const u = new URL(r.request().url()); if (u.hostname !== 'site.test') return r.abort();
    let f = path.join(dir, decodeURIComponent(u.pathname)); if (u.pathname === '/') f = path.join(dir, 'index.html');
    try { await r.fulfill({ status: 200, body: fs.readFileSync(f), headers: { 'content-type': mime(f) } }); } catch (e) { await r.fulfill({ status: 404, body: '' }); } });
  await ctx.addInitScript(() => { window.claude = { use: async () => null }; });
  const p = await ctx.newPage();
  await p.goto('https://site.test/');
  await p.evaluate(() => { const c = document.getElementById('view-classic'); if (c) c.checked = true; });
  await p.setInputFiles('#rom', rom);
  await p.waitForFunction(() => !document.getElementById('play').disabled, null, { timeout: 120000 });
  if (await p.$('#hub:not([hidden])')) await p.click('#hub [data-h="off"]'); else await p.click('#play');
  await p.waitForFunction(() => window.__romFull && window.__romFull.length > 0, null, { timeout: 120000 });
  const hex = await p.evaluate(() => { const g = window.__romFull.slice(0, 16777216); const at = (o, h) => h.match(/../g).every((x, i) => g[o + i] === parseInt(x, 16));
    if (g[0x2F88] === 0x80 && at(0x2F90, '281c403000283edbff2d3cdc')) { g[0x2F88] = 0x84; g.set([0x28, 0x1c, 0x40, 0x30, 0x80, 0x09, 0x06, 0x28, 0x3d, 0xd8, 0xc0, 0x46], 0x2F90); }
    let s = ''; for (let i = 0; i < g.length; i += 0x8000) s += String.fromCharCode.apply(null, g.subarray(i, i + 0x8000)); return btoa(s); });
  fs.writeFileSync(outF, Buffer.from(hex, 'base64')); console.log('wrote', outF, fs.statSync(outF).size);
  await b.close();
})();
