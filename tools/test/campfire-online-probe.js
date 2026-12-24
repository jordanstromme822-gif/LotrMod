// online-pair.js PROBE (v350): the host travels by campfire (window.__campfire.go, CAMP default cirith); both games
// must arrive in play in the camp's level with both heroes near its fire. ENDPROBE campfire-online-end.js.
(async () => {
  const M = (window.__mp && window.__mp.M) || window.__wideM, H = M.HEAPU8, sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const c = window.__campfire.camps.find((x) => x[0] === (window.__CAMP || 'cirith'));
  window.__campfire.go(c[0]);
  const st = (g) => { const iw = M._rotk_link_iwram(g), ew = M._rotk_link_ewram(g), r8 = (a) => a >= 0x03000000 ? H[iw + (a & 0x7fff)] : H[ew + (a & 0x3ffff)];
    const r16 = (a) => r8(a) | r8(a + 1) << 8, r32 = (a) => (r16(a) | r16(a + 2) << 16) >>> 0;
    const hs = [0, 1].map((i) => { const o = r32(0x03003c00 + i * 0x1ac); return o >>> 24 === 2 ? [r16(o + 0xae), r16(o + 0xb2)] : null; });
    return { st: r8(0x030041B0), lv: r8(0x03004174), nx: r8(0x030041F8), hs }; };
  let s; const t0 = Date.now();
  for (;;) { await sleep(1000); s = [st(0), st(1)]; if (s.every((x) => x.st === 1 && x.lv === c[4] && x.nx === c[4])) break; if (Date.now() - t0 > 90000) break; }
  await sleep(4000); s = [st(0), st(1)];
  const near = (h) => h && Math.abs(h[0] - c[2]) + Math.abs(h[1] - c[3]) < 400;
  return { camp: c[0], level: c[4], fire: [c[2], c[3]], games: s, ok: s.every((x) => x.st === 1 && x.lv === c[4] && near(x.hs[0]) && near(x.hs[1])), took: Date.now() - t0 };
})()
