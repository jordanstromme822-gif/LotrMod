// Card checks, page side (Phase 1.5, 2026-12-03): every write the Play Room page makes into the running game's memory,
// in 64-byte cards, with the page line (or page file) that made it. Injected as an init script by
// tools/test/region-walk.js (PASSES=1 INJ=tools/bytemap/page-watch.js); tools/bytemap/page-dump.js reads it back.
//
// The page reaches game memory three ways, all watched here:
//   M.HEAPU8[i] = v and M.HEAPU8.set(...)   (M.HEAPU8 is swapped for a watching Proxy; the engine's own JS keeps the real one)
//   subarrays of it                          (wrapped too, with their start offset)
//   DataView set* over the engine's memory   (DataView.prototype patched, only for that buffer)
(() => {
  if (location.hostname !== 'site.test') return;
  const cards = new Map();   // "where:card" -> Map(site -> writes)
  const site = () => { const s = new Error().stack.split('\n');
    for (let i = 2; i < s.length; i++) { const l = s[i]; if (/page-watch/.test(l)) continue; if (/<anonymous>|__puppeteer|playwright/.test(l)) return 'test';
      const m = /site\.test\/([^:?)\s]*)(?:\?[^:)\s]*)?:(\d+):\d+/.exec(l); if (m) return (m[1] || 'index.html') + ':' + m[2]; }
    return '?'; };
  let regions = [], buf = null;
  // where a heap offset lands in the GBA: game 0/1 IWRAM, EWRAM; otherwise "heap" (engine-owned, should never be written)
  const where = (off) => { for (const r of regions) if (off >= r.a && off < r.b) return [r.name, r.base + (off - r.a)]; return ['heap', off]; };
  const note = (off, len, s) => { s = s || site();
    for (let o = off; o < off + len; o = ((o >> 6) + 1) << 6) { const [w, addr] = where(o); const k = w + ':' + (addr >>> 6 << 6).toString(16);
      let c = cards.get(k); if (!c) cards.set(k, c = new Map()); c.set(s, (c.get(s) || 0) + 1); } };
  const wrap = (t, base) => new Proxy(t, {
    get(o, k) {
      if (k === '__raw') return o;
      if (k === 'set') return (src, at = 0) => { note(base + (at | 0), src.length); return o.set(src.__raw || src, at); };
      if (k === 'subarray') return (a, z) => { const sub = o.subarray(a, z); return wrap(sub, base + (sub.byteOffset - o.byteOffset)); };
      if (k === 'fill') return (v, a = 0, z = o.length) => { note(base + a, z - a); return o.fill(v, a, z); };
      if (k === 'copyWithin') return (tg, a, z = o.length) => { note(base + tg, z - a); return o.copyWithin(tg, a, z); };
      const v = o[k]; return typeof v === 'function' ? v.bind(o) : v; },
    set(o, k, v) { if (typeof k === 'string' && /^\d+$/.test(k)) { const i = +k; if (o[i] !== (v & 255)) note(base + i, 1); } o[k] = v; return true; },
  });
  for (const [m, n] of [['setUint8', 1], ['setInt8', 1], ['setUint16', 2], ['setInt16', 2], ['setUint32', 4], ['setInt32', 4], ['setFloat32', 4]]) {
    const f = DataView.prototype[m]; DataView.prototype[m] = function (at, ...r) { if (buf && this.buffer === buf) note(this.byteOffset + at, n); return f.call(this, at, ...r); }; }
  const hook = (M) => {
    if (!M || M.__pw) return; M.__pw = 1;
    let real = M.HEAPU8, prox = null, pr = null;
    Object.defineProperty(M, 'HEAPU8', { configurable: true, get() { if (pr !== real) { pr = real; prox = wrap(real, 0); buf = real.buffer; } return prox; }, set(v) { real = v; } });
    const re = () => { regions = []; const add = (name, a, base, len) => { if (a) regions.push({ name, a, b: a + len, base }); };
      try { if (M._rotk_link_iwram) { for (const g of [0, 1]) { add('g' + g + '.iwram', M._rotk_link_iwram(g), 0x03000000, 0x8000); if (M._rotk_link_ewram) { const ew = M._rotk_link_ewram(g); add('g' + g + '.ewram', ew, 0x02000000, 0x40000); add('g' + g + '.pal', ew + 0x48000, 0x05000000, 0x400); } } } } catch (e) {}
      try { add('iwram', M._rotk_iwram(), 0x03000000, 0x8000); add('ewram', M._rotk_ewram(), 0x02000000, 0x40000); } catch (e) {}
      try { if (M._rotk_rom) add('rom', M._rotk_rom(), 0x08000000, M._rotk_rom_size ? M._rotk_rom_size() : 0x2000000); } catch (e) {}
      try { if (M._rotk_vram) add('vram', M._rotk_vram(), 0x06000000, 0x18000); } catch (e) {}
      try { if (M._rotk_pal) add('pal', M._rotk_pal(), 0x05000000, 0x400); } catch (e) {} };
    re(); setInterval(re, 2000);   // a 2-player game moves its memory when it starts
  };
  setInterval(() => hook(window.__wideM), 50);
  window.__pageCards = () => { const o = {}; for (const [k, c] of cards) o[k] = Object.fromEntries(c); return { regions: regions.map(r => r.name), cards: o }; };
})();
