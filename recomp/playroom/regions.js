// Per-region loading (v280, plan Phase 2 "per-region loading, so the Play Room page doesn't grow about 1.3 MB with
// every region"). A region's game data (tools/region/pack.py region.bin: the BMP2 zone table, maps, metatiles,
// collision) is its own file next to the page instead of text inside it, fetched as the page opens and put into the
// game's cartridge (its ROM window) just before an engine starts, in 1-player, P2 and online alike.
// The engine also has rotk_rom()/rotk_rom_size() (recomp/link/shim-one.cpp) for swapping regions in while playing,
// for when there are more regions than room.
(() => {
  if (window.__regionsIn) return;
  const REGIONS = [{ level: 51, file: "maps/x/R51data.wasm?v=280", at: 0x1C80000, size: __SIZE51__ }];
  const get = async (r) => {
    for (let t = 0; t < 4; t++) {
      try { const res = await fetch(r.file); if (res.ok) { const b = new Uint8Array(await res.arrayBuffer()); if (b.length === r.size) return b; } } catch (e) {}
      await new Promise((ok) => setTimeout(ok, 1500 * (t + 1)));
    }
    throw new Error("couldn't load the region data (" + r.file.split("?")[0] + ")");
  };
  const loads = REGIONS.map((r) => { const p = get(r); p.catch(() => {}); return p; });
  window.__regions = REGIONS;
  window.__regionsIn = async (game) => {
    const data = await Promise.all(loads);
    REGIONS.forEach((r, i) => { if (game && game.length >= r.at + r.size) game.set(data[i], r.at); });
    return game;
  };
})();
