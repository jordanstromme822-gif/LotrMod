// online-pair.js PROBE for the champions (v350): in the host page, walk the party through the Stairs' records near
// Gorbag (page writes travel to both pages with the buttons), then fell him through the game's dying path in both games.
(async () => {
  const M = (window.__mp && window.__mp.M) || window.__wideM, H = M.HEAPU8, sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const games = [0, 1].map((g) => ({ iw: M._rotk_link_iwram(g), ew: M._rotk_link_ewram(g) }));
  const at = (G, a) => a >= 0x03000000 ? G.iw + (a & 0x7fff) : G.ew + (a & 0x3ffff);
  const r8 = (G, a) => H[at(G, a)], r16 = (G, a) => r8(G, a) | r8(G, a + 1) << 8, r32 = (G, a) => (r16(G, a) | r16(G, a + 2) << 16) >>> 0;
  const w8 = (a, v) => { for (const G of games) H[at(G, a)] = v; };
  const put = (x, y) => { for (const G of games) for (const i of [0, 1]) { const o = r32(G, 0x03003c00 + i * 0x1ac); if (o >>> 24 !== 2) continue;
    for (const b of [0xac, 0xb4, 0xcc]) { H[at(G, o + b + 2)] = x & 255; H[at(G, o + b + 3)] = x >> 8; H[at(G, o + b + 6)] = y & 255; H[at(G, o + b + 7)] = y >> 8; }
    H[at(G, o + 0x17C)] = r8(G, o + 0xD0); H[at(G, o + 0x17D)] = r8(G, o + 0xD1); } };
  const G0 = games[0], C = { type: 0x1a, grp: 1, x: 710, y: 7645 };
  const p0 = r32(G0, 0x03003234), NG = r16(G0, p0); let rec = 0; const near = [];
  for (let g = 0; g < NG; g++) { const gb = p0 + r16(G0, p0 + 2 + 2 * g), m = r16(G0, gb); for (let k = 0; k < m; k++) { const a = gb + r16(G0, gb + 2 + 2 * k);
    const x = r16(G0, a + 12), y = r16(G0, a + 14);
    if (r8(G0, a + 8) === C.type && r8(G0, a + 16) === C.grp && x === C.x && y === C.y) rec = a;
    else if (r8(G0, a + 8) !== 3 && Math.abs(x - C.x) + Math.abs(y - C.y) < 1500) near.push([x, y]); } }
  if (!rec) return { err: 'no record', lv: r8(G0, 0x03004174) };
  let o = 0;
  for (const [x, y] of near) { put(x + 30, y); await sleep(450); o = r32(G0, rec); if (o >>> 24 === 2) break; }
  for (let i = 0; i < 20 && o >>> 24 !== 2; i++) { put(C.x + 34, C.y); await sleep(300); o = r32(G0, rec); }
  if (o >>> 24 !== 2) return { err: 'never came alive', swept: near.length };
  put(r16(G0, o + 0xae) + 34, r16(G0, o + 0xb2)); await sleep(1500);
  const alive = { hp: [r16(games[0], o + 0x5A), r16(games[1], o + 0x5A)], seen: [r8(games[0], 0x0203FFB5), r8(games[1], 0x0203FFB5)] };
  // a real kill: hit points down to 1 in both games, then the host's hero swings (A, the page's x key) facing it
  const key = (type, k) => { const e = new KeyboardEvent(type, { key: k, bubbles: true }); window.dispatchEvent(e); };
  w8(o + 0x5A, 1); w8(o + 0x5B, 0);
  put(r16(G0, o + 0xae) + 30, r16(G0, o + 0xb2)); await sleep(300);
  key('keydown', 'ArrowLeft'); await sleep(250); key('keyup', 'ArrowLeft'); key('keydown', 'x');
  let ev = 0; const trace = [];
  for (let i = 0; i < 60 && !ev; i++) { await sleep(200); ev = r8(G0, 0x0203FFB4); if (r16(G0, o + 0x5A) > 1) { w8(o + 0x5A, 1); w8(o + 0x5B, 0); }
    if (i % 10 === 9) { key('keyup', 'x'); put(r16(G0, o + 0xae) + 30, r16(G0, o + 0xb2)); key('keydown', 'ArrowLeft'); await sleep(150); key('keyup', 'ArrowLeft'); key('keydown', 'x'); } if (i % 5 === 0) trace.push([r16(G0, o + 0x5A), r8(G0, o + 0x62), r8(G0, o + 0x64), r32(G0, rec).toString(16), r16(games[1], o + 0x5A), r8(games[1], o + 0x62), r8(G0, 0x030041B0)]); }
  key('keyup', 'x');
  return { alive, ev, trace, o: o.toString(16), bits: [r32(games[0], 0x0203FFB0), r32(games[1], 0x0203FFB0)], kept: localStorage.getItem('rotk-champions') };
})()
