// Per-region loading. A region's game data (tools/region/pack.py region.bin: the BMP2 zone table, maps, metatiles,
// collision) is its own file next to the page (v280) instead of text inside it.
// v281 (plan Phase 2 "load a region's data while playing, at the moment the hero walks into it"): a 1-player game no
// longer waits for the region files before it starts. The files download in the background; each one is put into the
// running game's cartridge (rotk_rom, recomp/link/shim-one.cpp) as soon as it arrives. If the hero reaches a door into
// a region whose data hasn't arrived yet (the game writes the next level to 0x030041F8 about 17 frames before the new
// level loads), or loads a save made inside it, the game holds on that moment ("Loading <area>…") until the data is
// in, then carries on. The ROM window past 16 MB holds map data only, never code, so writing it while playing is safe.
// 2-player and online games still take the data before they start (both games must read the same cartridge).
(() => {
  if (window.__regionsIn) return;
  const REGIONS = [{ level: 51, name: "Isengard", file: "maps/x/R51data.wasm?v=280", at: 0x1C80000, size: __SIZE51__ }];
  const NEXT = 0x030041F8, LEVEL = 0x03004174;
  const st = { got: REGIONS.map(() => null), put: [], held: null, heldMs: 0, err: null };
  window.__regionsState = st;
  const bufs = [];   // page-side copies of the cartridge that later engines are made from (P2 joining)
  const get = async (r, i) => {
    for (let t = 0; ; t++) {
      try { const res = await fetch(r.file); if (res.ok) { const b = new Uint8Array(await res.arrayBuffer()); if (b.length === r.size) { st.got[i] = b; return b; } } } catch (e) {}
      st.err = "retry " + r.file.split("?")[0] + " (" + (t + 1) + ")";
      await new Promise((ok) => setTimeout(ok, Math.min(15000, 1500 * (t + 1))));   // keep trying: a held game waits for it
    }
  };
  const loads = REGIONS.map((r, i) => { const p = get(r, i); p.then(() => fill(), () => {}); return p; });
  const fitIn = (b, r, d) => { if (b && b.length >= r.at + r.size) b.set(d, r.at); };
  // the engine running now (1-player only: a link engine got the data before it started)
  const engine = () => { const M = window.__wideM; if (!M || !M._rotk_rom || !M.HEAPU8) return null; try { if (M._rotk_link_on && M._rotk_link_on()) return null; } catch (e) {} return M; };
  const fill = () => {
    REGIONS.forEach((r, i) => { const d = st.got[i]; if (!d) return; for (const b of bufs) if (!b.done) fitIn(b.buf, r, d); });
    if (REGIONS.every((r, i) => st.got[i])) for (const b of bufs) b.done = true;
    const M = engine(); if (!M) return;
    REGIONS.forEach((r, i) => {
      const d = st.got[i]; if (!d || st.put[i] === M) return;
      try { const p = M._rotk_rom(), n = M._rotk_rom_size(); if (p && n >= r.at + r.size) { M.HEAPU8.set(d, p + r.at); st.put[i] = M; } } catch (e) {}
    });
  };
  window.__regions = REGIONS;
  // wait: all region data in before returning (2-player and online). Otherwise put in what has arrived and keep the
  // buffer, so the rest goes in when it comes.
  window.__regionsIn = async (game, wait = true) => {
    if (wait) { await Promise.all(loads); REGIONS.forEach((r, i) => fitIn(game, r, st.got[i])); return game; }
    bufs.push({ buf: game }); fill(); return game;
  };
  window.__regionsTrack = (buf) => { bufs.push({ buf }); fill(); };
  // the hold: before the game loads a region level whose data isn't in its cartridge yet
  let banner = null;
  const say = (t) => {
    try {
      if (!banner && t) { banner = document.createElement("div"); banner.id = "regionWait"; banner.style.cssText = "position:fixed;left:50%;top:40%;transform:translate(-50%,-50%);z-index:60;padding:10px 18px;border-radius:10px;background:rgba(20,16,10,.85);color:#e8d9a8;font:600 15px system-ui,sans-serif;border:1px solid #8a6d2f;pointer-events:none"; document.body.appendChild(banner); }
      if (banner) { banner.textContent = t || ""; banner.hidden = !t; }
    } catch (e) {}
  };
  const watch = () => {
    const M = engine();
    if (M) {
      if (REGIONS.some((r, i) => st.got[i] && st.put[i] !== M)) fill();
      let need = -1;
      try {
        const iw = M._rotk_iwram(), H = M.HEAPU8, nx = H[iw + (NEXT & 0x7fff)], lv = H[iw + (LEVEL & 0x7fff)];
        REGIONS.forEach((r, i) => { if (st.put[i] !== M && (nx === r.level || lv === r.level)) need = i; });
      } catch (e) {}
      if (need >= 0) {
        if (!st.held) { st.held = { M, since: performance.now(), level: REGIONS[need].level }; }
        try { M._rotk_pause(1); } catch (e) {}   // again each check: other page code may lift a pause
        if (performance.now() - st.held.since > 400) say("Loading " + REGIONS[need].name + "…");
      } else if (st.held) {
        st.heldMs += performance.now() - st.held.since;
        try { if (st.held.M === M && document.visibilityState !== "hidden") M._rotk_pause(0); } catch (e) {}
        st.held = null; say("");
      }
    }
    setTimeout(watch, 4);
  };
  setTimeout(watch, 4);
})();
