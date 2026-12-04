//@ module: 016-v177-jordan-2026-11-16.js
//@ feature: Enemies in 16 facings (v177, Jordan 2026-11-16: "Next do enemies"): their in-between pictures, gzipped next to the page.
//@ from: v295 page lines 5938-5963
//@ sets: __enemy16 __enemy16P __toggleEnemyChase __toggleFree __wideLog
//@ reads: __mp __turn16 __wideM
//@ elements: freeSetup
  // Enemies in 16 facings (v177, Jordan 2026-11-16: "Next do enemies"): their in-between pictures, gzipped next to the page.
  window.__enemy16P = (async () => {
    try {
      const r = await fetch("wide/turn32.wasm?v=209"); if (!r.ok) throw new Error("turn32 " + r.status);   // v209: heroes + enemies, 32 facings
      const b = new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
      if (b.length > 0x10000 && b[0] === 0x54 && b[1] === 0x33 && b[2] === 0x32) window.__enemy16 = b;
    } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("enemy16: " + e); }
  })();
  const enemyChase = () => { try { return localStorage.getItem("rotk-enemy-chase") !== "0"; } catch (e) { return true; } };
  window.__toggleEnemyChase = () => { try { localStorage.setItem("rotk-enemy-chase", enemyChase() ? "0" : "1"); } catch (e) {} };
  // Free-angle joystick + 16 facings (test, Jordan 2026-11-11: "re draw the gaps in between the animation frames to make
  // 360 degree motion look smooth", tried on Frodo). 1-player Wide only. The stick's exact screen angle goes to EWRAM
  // 0x0203FFC0 (+0 bit 0 on, bit 1 held; +1 angle 0-255, 0 = up, clockwise) and the hero's update (object + 0x14) is
  // pointed at the ROM hook 0x0809F001 (tools/turn16/turn16.c), which turns his walk to that angle after the game's own
  // 8-way step and shows Frodo's in-between pictures (tools/turn16/gen16.py, ROM 0x0808A000). The d-pad still gets the
  // nearest of the game's 8 directions, so everything else (walk state, attacks) works as before. Off: rotk-free = "0".
  const FREE_HOOK = 0x0808A001 /* v194: tools/feel hero_feel at ROM 0x8A000, which runs 0x0809F001 first */, FREE_GAME = 0x080236B9, FREE_MB = 0x3FFC0;
  const freeOn = () => true;   // v198: always Free 360
  const freeLabel = () => { const b = document.getElementById("freeSetup"); if (b) b.textContent = "Joystick: " + (freeOn() ? "Free 360°" : "8 ways"); };
  window.__toggleFree = () => {};
  window.addEventListener("DOMContentLoaded", freeLabel);
  setTimeout(freeLabel, 0);
  // The solo Wide engine only (it has _rotk_ewram and no link), with the hook in its ROM.
  // v179 (one engine): local P2 games too; the writes go into both games (P1 is player 0 in both).
  const freeM = () => { const M = window.__wideM; return M && window.__turn16 && typeof M._rotk_ewram === "function" && !(M._rotk_link_on && (!M._rotk_link_on() || (window.__mp && window.__mp.online && !window.__mp.sync))) ? M : null; };
  const freeNet = () => !!(window.__mp && window.__mp.online);   // v180: online, each page writes its own player's mailbox; the engine sends it on
