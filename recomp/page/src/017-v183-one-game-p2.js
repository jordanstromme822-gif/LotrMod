//@ module: 017-v183-one-game-p2.js
//@ feature: v183: one-game P2 (the second game is switched off): only P1's game, whose queue is the one that empties.
//@ from: v293 page lines 5964-6023
//@ iwram: 0x3C00 0x41A4 0x41B0
//@ ewram: 0x3FC00 0x3FC40 0x3FC41
//@ sets: __applyCpu __freeActive __freeDir8 __freeStick __stickUser __toggleCpu
//@ reads: __hitStepLock __mp __wideM
//@ elements: cpuSetup
  // v183: one-game P2 (the second game is switched off): only P1's game, whose queue is the one that empties.
  const freeGames = (M) => M._rotk_link_on ? (M._rotk_link_is_one && M._rotk_link_is_one() ? [0] : [0, 1]).map((i) => [M._rotk_link_iwram(i), M._rotk_link_ewram(i)]) : [[M._rotk_iwram(), M._rotk_ewram()]];
  let freeLast = [-1, -1];
  window.__freeStick = (held, ang, mine) => {
    if (!mine) { window.__stickUser = [held, ang]; if (window.__hitStepLock) return; }   // v223: the melee step steers for a moment
    const M = freeM(); if (!M) return;
    try {
      const H = M.HEAPU8, fa = freeOn() ? (held ? 3 : 1) : 0, a = held ? ang & 255 : 0;
      if (!M._rotk_link_on) { const e = M._rotk_ewram() + FREE_MB; H[e] = fa; if (held) H[e + 1] = a; return; }
      if (freeNet()) { const p = window.__mp.me & 1; for (const [, ew] of freeGames(M)) { const e = ew + FREE_MB + 4 * p; H[e] = fa; if (held) H[e + 1] = a; } return; }
      // P2 game: queue the change for one game tick that neither game has reached yet (turn16.c fa_queue), in both games
      if (fa === freeLast[0] && a === freeLast[1]) return;
      const g = freeGames(M), dv = new DataView(H.buffer), t = Math.max(...g.map(([iw]) => dv.getUint32(iw + 0x41A4, true))) + 2;
      if (g.some(([, ew]) => ((H[ew + 0x3FC41] - H[ew + 0x3FC40]) & 255) >= 8)) return;   // a full queue: try again next call, in both games alike
      freeLast = [fa, a];
      for (const [, ew] of g) { const q = ew + 0x3FC00, n = H[q + 0x41], e = q + 8 * (n & 7); dv.setUint32(e, t, true); H[e + 4] = fa; H[e + 5] = a; H[q + 0x41] = (n + 1) & 255; }
    } catch (e) {}
  };
  // Screen angle (0 = up, clockwise, 256 steps) -> the game's d-pad direction (0 = up, clockwise, 8 steps), through the
  // same 16 facings the hook uses (the ground is squashed 2:1 on screen, so 'up-right' runs at 63 degrees).
  // v223 (Jordan: "character glides a lot"): the same table, rounding and border hold as the 32-facing hook
  // (tools/turn16/turn16.c: want = F32[angle], kept until 3 steps into the next facing, +0xF8 = (want + 2) >> 2), so the
  // game's d-pad way always matches the facing the hook gives him. Before, about a quarter of the stick's angles
  // disagreed: each tick the game turned him back and restarted his walk picture, so he slid with his legs still.
  const F32T = [0,0,0,0,0,0,0,0,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7,7,8,8,8,8,8,9,9,9,9,10,10,10,10,11,11,11,11,11,12,12,12,12,12,12,12,13,13,13,13,13,13,13,13,14,14,14,14,14,14,14,14,14,14,14,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,17,17,17,17,17,17,17,17,17,17,17,17,17,17,17,18,18,18,18,18,18,18,18,18,18,18,19,19,19,19,19,19,19,19,20,20,20,20,20,20,20,21,21,21,21,21,22,22,22,22,23,23,23,23,24,24,24,24,24,25,25,25,25,26,26,26,26,27,27,27,27,27,28,28,28,28,28,28,28,29,29,29,29,29,29,29,29,30,30,30,30,30,30,30,30,30,30,30,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,0,0,0,0,0,0,0];
  let fd8Last = -1;
  window.__freeDir8 = (ang) => {
    const a = ang & 255; let w = F32T[a];
    if (fd8Last >= 0 && w !== fd8Last && (F32T[(a + 3) & 255] === fd8Last || F32T[(a - 3) & 255] === fd8Last)) w = fd8Last;
    fd8Last = w;
    return ((w + 2) >> 2) & 7;
  };
  window.__freeActive = () => !!(freeOn() && freeM());
  setInterval(() => {
    const M = freeM(); if (!M) return;
    try {
      const H = M.HEAPU8, dv = new DataView(H.buffer);
      const net = freeNet(), me = net ? window.__mp.me & 1 : 0;
      for (const [iw, ew] of freeGames(M)) {
      if (H[iw + 0x41B0] !== 1) continue;                            // gameplay only
      const one = !net && !!(M._rotk_link_is_one && M._rotk_link_is_one());   // v199: one-game P2 is player 1 in game 0
      for (let p = 0; p < (net || one ? 2 : 1); p++) {               // online: both heroes (both are people); one-game P2 too (smooth start, legs)
        const hero = dv.getUint32(iw + 0x3C00 + 0x1AC * p, true);
        if (hero < 0x02000000 || hero >= 0x02040000) continue;
        const at = ew + (hero - 0x02000000) + 0x14, cur = dv.getUint32(at, true);
        if (cur === FREE_GAME || cur === 0x09400001 || cur === 0x0809F001) dv.setUint32(at, FREE_HOOK, true);   // v194: one hook for every engine (0x09400001 was v191-v193)   // always on: it also turns Frodo's crossbows (16 facings)
      }
      if (!freeOn()) H[ew + FREE_MB + 4 * me] = 0;                   // joystick 8 ways: the hook leaves his walk alone
      if (!net || me === 0) H[ew + FREE_MB + 3] = enemyChase() ? 1 : 0;   // v177: chasing enemies (online: the host's setting)
      }
    } catch (e) {}
  }, 8);
  // Engine speed (Jordan, 2026-11-10: lift the GBA limits so big scenes with many monsters run at full speed): runs the
  // emulated CPU 1x-4x faster in the 1-player Wide engine. The game itself still runs at its normal pace; only slowdown goes.
  // Not used in 2-player (both sides must match), and 1x is the default.
  const CPU_STEPS = [100, 200, 300, 400];
  const cpuGet = () => 100;   // v198: always 1x
  window.__applyCpu = () => { const M = window.__wideM; if (M && typeof M._rotk_cpu_speed === "function") M._rotk_cpu_speed(cpuGet()); };
  const cpuShow = () => { const b = document.getElementById("cpuSetup"); if (b) b.textContent = "Engine speed: " + (cpuGet() / 100) + "x"; };
  window.__toggleCpu = () => {};
