//@ module: 013-sharp-hd-for-the-wide-view-jordan-2026.js
//@ feature: Sharp HD for the wide view (Jordan, 2026-11-07: "Upgrade graphics"): the same passes as Classic's picture
//@ from: v295 page lines 5721-5827
//@ iwram: 0x41B0 0x41F8
//@ sets: __rotkLook __rotkLookSnap __rotkWasMenu
//@ reads: __dayT __rotkNightForce __sunT __wideM
  // Sharp HD for the wide view (Jordan, 2026-11-07: "Upgrade graphics"): the same passes as Classic's picture
  // (our scene pass, then ScaleFX at 3x), run here with WebGL2 because this engine draws its own pictures.
  // Returns null when the phone can't run it; the caller then draws plain pixels.
  // Looks for Rich lighting: one per group of levels (the same groups as the Siege picker). L = look values.
  const LIGHT_LOOKS = (() => {
    const base = { ShadowTint: [0.0, 0.0, 0.02], HiTint: [0.03, 0.02, 0.0], GlowTint: [1.0, 0.85, 0.65], FogCol: [0.1, 0.1, 0.12], Gain: [1.04, 1.03, 1.0],
      Sat: 1.15, GlowK: 1.0, Clarity: 0.7, Relief: 0.9, Vig: 0.22, Fog: 0.0, Lift: 0.0, Amount: 1.0, Sun: 0.10, Thr: 0.55, Water: 1.0, WaterCol: [0.16, 0.42, 0.62],
      Night: 0.0, NightTint: [1.0, 1.0, 1.0], TorchK: 0.0, TorchCol: [1.0, 0.8, 0.6], LThr: 0.84, Mist: 0.0, MistCol: [0.55, 0.62, 0.72], AO: 0.0, Ash: 0.0, Rain: 0.0, FireK: 1.0, TreeK: 1.0, ShadeK: 1.0, SunSh: 0.85, TorchSh: 1.0, SunDX: 0.2, SunDY: 0.3, Warm: 0.0, ShCol: [0.4, 0.45, 0.64], Clean: 0.9 };
    const L = (o) => Object.assign({}, base, o);
    const looks = {
      menu: L({ Clean: 0.0, SunSh: 0.0, TorchSh: 0.0, FireK: 0.0, TreeK: 0.0, ShadeK: 0.0, Water: 0.0, Relief: 0.5, Clarity: 0.5, Vig: 0.14, Sun: 0.06, GlowK: 0.8, Sat: 1.15, Gain: [1.05, 1.04, 1.02], HiTint: [0.04, 0.03, 0.0], ShadowTint: [0.0, 0.0, 0.03] }),
      Woods: L({ ShadowTint: [-0.01, 0.02, 0.035], HiTint: [0.03, 0.035, 0.0], Gain: [1.03, 1.06, 0.98], Sat: 1.18, Sun: 0.16, Vig: 0.26 }),
      // Fangorn (v297, 2026-12-04): "dim and stuffy" (Tolkien): the light comes green and low through the leaves,
      // shadows deepen under the trees, a faint green haze hangs in the air.
      Fangorn: L({ ShadowTint: [-0.025, 0.01, 0.01], HiTint: [0.0, 0.03, 0.0], Gain: [0.86, 0.93, 0.82], Sat: 1.0, Sun: 0.04, GlowK: 0.6, Vig: 0.45, AO: 0.35, Mist: 0.1, MistCol: [0.3, 0.4, 0.28], Fog: 0.04, FogCol: [0.1, 0.16, 0.08], GlowTint: [0.88, 1.0, 0.7] }),
      Plains: L({ ShadowTint: [0.0, 0.0, 0.03], HiTint: [0.06, 0.04, 0.0], Gain: [1.06, 1.04, 0.97], Sat: 1.14, Sun: 0.18 }),
      "River & water": L({ WaterCol: [0.12, 0.45, 0.55], ShadowTint: [-0.02, 0.015, 0.05], HiTint: [0.03, 0.03, 0.02], Gain: [1.0, 1.04, 1.06], Sat: 1.16, GlowTint: [0.8, 0.95, 1.0] }),
      "Ships & docks": L({ WaterCol: [0.12, 0.38, 0.55], ShadowTint: [-0.01, 0.01, 0.05], HiTint: [0.05, 0.03, 0.0], Gain: [1.02, 1.02, 1.03], Sat: 1.1, Fog: 0.05, FogCol: [0.35, 0.42, 0.5] }),
      "Camps & houses": L({ ShadowTint: [0.0, 0.0, 0.03], HiTint: [0.07, 0.04, 0.0], Gain: [1.07, 1.03, 0.95], GlowK: 1.2, Thr: 0.5 }),
      "Snow & ice": L({ ShadowTint: [-0.02, 0.01, 0.07], HiTint: [0.02, 0.03, 0.05], Gain: [1.02, 1.05, 1.09], Sat: 1.0, GlowK: 0.7, GlowTint: [0.8, 0.9, 1.0], Thr: 0.62, Fog: 0.06, FogCol: [0.7, 0.78, 0.9] }),
      Lava: L({ SunSh: 0.3, Night: 0.3, NightTint: [0.85, 0.55, 0.5], TorchK: 0.3, Ash: 0.7, AO: 0.35, ShadowTint: [0.05, -0.005, -0.02], HiTint: [0.03, 0.0, -0.01], Gain: [1.03, 0.97, 0.92], Sat: 1.15, GlowK: 1.15, GlowTint: [1.0, 0.5, 0.2], Thr: 0.6, Vig: 0.34, Fog: 0.05, FogCol: [0.3, 0.06, 0.02] }),
      Wasteland: L({ SunSh: 0.3, Night: 0.4, NightTint: [0.8, 0.58, 0.52], TorchK: 0.8, Ash: 0.55, AO: 0.35, ShadowTint: [0.03, 0.0, 0.0], HiTint: [0.06, 0.03, -0.01], Gain: [1.05, 1.0, 0.94], Sat: 1.0, GlowK: 1.2, GlowTint: [1.0, 0.6, 0.35], Vig: 0.32, Fog: 0.06, FogCol: [0.25, 0.14, 0.1] }),
      Mountains: L({ WaterCol: [0.12, 0.36, 0.6], ShadowTint: [-0.01, 0.0, 0.04], HiTint: [0.04, 0.03, 0.01], Gain: [1.03, 1.03, 1.03], Clarity: 0.7, Fog: 0.04, FogCol: [0.55, 0.6, 0.7] }),
      "Red rock": L({ ShadowTint: [0.03, 0.0, 0.01], HiTint: [0.06, 0.03, 0.0], Gain: [1.06, 1.0, 0.95], Sat: 1.12, Clarity: 0.65, Vig: 0.28 }),
      Fortress: L({ ShadowTint: [-0.005, 0.0, 0.035], HiTint: [0.05, 0.035, 0.01], Gain: [1.05, 1.03, 0.99], Clarity: 0.7, GlowK: 1.1, Sun: 0.14, Vig: 0.26 }),
      City: L({ ShadowTint: [-0.005, 0.005, 0.04], HiTint: [0.05, 0.04, 0.02], Gain: [1.05, 1.04, 1.02], Clarity: 0.65, Sun: 0.16 }),
      "Dwarf halls": L({ SunSh: 0.0, Night: 0.35, NightTint: [0.7, 0.72, 0.85], TorchK: 1.0, AO: 0.4, ShadowTint: [0.0, 0.0, 0.04], HiTint: [0.07, 0.04, 0.0], Gain: [1.06, 1.02, 0.94], GlowK: 1.5, GlowTint: [1.0, 0.7, 0.4], Thr: 0.45, Vig: 0.42, Sun: 0.0, Fog: 0.05, FogCol: [0.03, 0.03, 0.06] }),
      Caves: L({ SunSh: 0.0, Night: 0.35, NightTint: [0.68, 0.72, 0.85], TorchK: 1.0, AO: 0.4, ShadowTint: [-0.01, 0.0, 0.05], HiTint: [0.06, 0.04, 0.0], Gain: [1.04, 1.02, 0.98], GlowK: 1.4, GlowTint: [1.0, 0.75, 0.45], Thr: 0.45, Vig: 0.45, Sun: 0.0, Fog: 0.06, FogCol: [0.02, 0.03, 0.06] }),
      Ruins: L({ ShadowTint: [0.0, 0.01, 0.04], HiTint: [0.04, 0.03, 0.0], Sat: 1.05, Clarity: 0.65, Vig: 0.3, Fog: 0.05, FogCol: [0.4, 0.42, 0.45] }),
      // Moods (Jordan, 2026-11-10): misty night at Helm's Deep, ash and red sky over Mordor, torch-lit halls and caves.
      // v299 (Helm's Deep art pass, 2026-12-04): the storm of the night of the battle ("a great storm... rain beat down",
      // The Two Towers). By day the Westfold lies under low grey cloud in a steady rain (no sun, soft shadows, cool and a
      // little washed out); at night the rain comes harder over the misty night look.
      "Helm's Deep day": L({ Rain: 0.55, Sun: 0.02, SunSh: 0.25, Gain: [0.9, 0.93, 0.98], Sat: 0.92, ShadowTint: [-0.01, 0.0, 0.04], HiTint: [0.0, 0.01, 0.02], Mist: 0.22, MistCol: [0.5, 0.55, 0.62], Vig: 0.32, AO: 0.2, Fog: 0.05, FogCol: [0.42, 0.46, 0.52], GlowK: 0.8, Clarity: 0.65 }),
      "Helm's Deep": L({ Rain: 0.85, Night: 0.9, NightTint: [0.36, 0.42, 0.56], TorchK: 1.0, TorchCol: [1.0, 0.72, 0.45], Mist: 0.6, MistCol: [0.36, 0.42, 0.52], AO: 0.45, Vig: 0.42, Sun: 0.0, GlowK: 1.3, Sat: 1.1, ShadowTint: [-0.01, 0.0, 0.04], HiTint: [0.03, 0.02, 0.0], Gain: [1.02, 1.02, 1.03] }),
      Mordor: L({ SunSh: 0.3, Night: 0.55, NightTint: [0.78, 0.5, 0.45], TorchK: 0.9, TorchCol: [1.0, 0.7, 0.45], Ash: 0.8, Mist: 0.22, MistCol: [0.3, 0.12, 0.08], AO: 0.4, Vig: 0.4, Sun: 0.0, GlowK: 1.25, GlowTint: [1.0, 0.55, 0.25], ShadowTint: [0.04, 0.0, -0.01], HiTint: [0.04, 0.0, -0.01], Gain: [1.04, 0.97, 0.92] }),
      level: base,
    };
    const GROUPS = [["Woods", [19, 20, 21, 22, 23, 36, 38, 59, 60]], ["Fangorn", [37]], ["Plains", [92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 109, 110, 112, 114, 118, 119, 120]], ["River & water", [0, 2, 3, 39]], ["Ships & docks", [14, 15, 24, 25]], ["Camps & houses", [1, 61, 108, 111, 113]], ["Snow & ice", [48, 122, 123, 124, 125, 126, 127, 128, 129]], ["Lava", [16, 17, 18, 28, 29, 42]], ["Wasteland", [26, 27, 40, 41, 43, 50, 51]], ["Mountains", [6, 7, 8, 10, 12, 13, 74, 75, 76, 77, 78, 79, 80]], ["Red rock", [30, 31, 32, 34]], ["Fortress", [4, 5, 9, 46, 47, 53, 55, 56, 57, 58]], ["City", [63, 67, 68, 69, 71, 72, 73, 90, 91]], ["Dwarf halls", [49, 81, 82, 83, 84]], ["Caves", [52, 54, 85, 86, 87, 88, 89, 115, 116, 117]], ["Ruins", [121]], ["Helm's Deep", [46, 47]], ["Mordor", [6, 7, 8, 10, 12, 13, 58]]];
    const byLevel = {}; for (const [g, ls] of GROUPS) for (const n of ls) byLevel[n] = g;
    // Day and night run on play time (v171): 4 min of play is day, 4 min is night. nightness 0 = day, 1 = night.
    let playT = 0; try { playT = +localStorage.getItem("rotk-playT") || 0; } catch (e) {}
    const NIGHT = { SunSh: 0.4, ShCol: [0.36, 0.42, 0.62], Night: 0.9, NightTint: [0.32, 0.38, 0.52], TorchK: 1.0, Mist: 0.45, MistCol: [0.36, 0.42, 0.52], AO: 0.4, Sun: 0.0, Vig: 0.4, GlowK: 0.4 };   // less of the day glow: sunlit grass would glow warm
    const FIXED = { Mordor: 1, Lava: 1, Wasteland: 1, Caves: 1, "Dwarf halls": 1 };
    // v221: no day and night underground or indoors. Level -> the group whose look it keeps (fixed, no clock).
    const UNDER = { 48: "Caves", 4: "Fortress", 5: "Fortress", 15: "Ships & docks", 53: "Fortress", 57: "Fortress", 67: "City" };
    // v247: morning, noon, dusk and night (v249: 5, 13, 5 and 7 minutes of play, fading over 2 minutes)
    // (Jordan 2026-11-22). Weights for the four, adding up to 1. window.__dayT (seconds) pins the clock for tests.
    const CYC = 1800, PH = [300, 780, 300, 420], FADE = 120;   // v249: morning 5, noon 13, dusk 5, night 7 min (Valheim-like)
    const dayT = () => { const t = typeof window.__dayT === "number" ? window.__dayT : playT; return ((t % CYC) + CYC) % CYC; };
    const phaseW = () => {
      if (typeof window.__rotkNightForce === "number") { const k = window.__rotkNightForce; return [0, 1 - k, 0, k]; }
      // v249: each phase holds its full weight, crossing over FADE seconds centred on every change
      const t = dayT(), w = [0, 0, 0, 0];
      let b = 0;
      for (let i = 0; i < 4; i++) {
        const s0 = b, e0 = b + PH[i]; b = e0;
        let d = Math.min(t - s0, e0 - t);                       // inside the phase: distance to its nearer edge
        if (t < s0 || t >= e0) d = -Math.min(Math.abs(t - s0), Math.abs(t - e0), Math.abs(t + CYC - e0), Math.abs(s0 + CYC - t));
        const x = Math.min(1, Math.max(0, (d + FADE / 2) / FADE)); w[i] = x * x * (3 - 2 * x);
      }
      const sum = w[0] + w[1] + w[2] + w[3] || 1;
      return w.map((v) => v / sum);
    };
    const nightness = () => phaseW()[3];
    const MORN = { Gain: [1.06, 1.02, 0.94], HiTint: [0.07, 0.045, 0.0], ShadowTint: [0.0, 0.0, 0.045] };
    const DUSK = { Gain: [1.07, 0.93, 0.84], HiTint: [0.09, 0.03, -0.01], ShadowTint: [0.01, -0.01, 0.06], Sat: 1.08, Vig: 0.32, Night: 0.15, NightTint: [0.9, 0.7, 0.72], TorchK: 0.5 };
    const mixW = (parts) => { const o = {}, a = parts[0][0];
      for (const key in a) { if (Array.isArray(a[key])) { const v = [0, 0, 0]; for (const [lk, w] of parts) for (let j = 0; j < 3; j++) v[j] += lk[key][j] * w; o[key] = v; }
        else { let v = 0; for (const [lk, w] of parts) v += lk[key] * w; o[key] = v; } }
      return o; };
    const INSIDE = { 16: 1, 17: 1, 18: 1, 28: 1 };   // Mount Doom's insides: no clock
    const blend = (a, b, k) => { const o = {}; for (const key in a) { const x = a[key], y = key in b ? b[key] : x; o[key] = Array.isArray(x) ? x.map((v, j) => v + (y[j] - v) * k) : x + (y - x) * k; } return o; };
    // The sun follows the clock (2026-11-17): shadow direction per unit of height. Morning: long, to the left;
    // midday: short, down and a little right (the art's own top-left light); evening: long, to the right. The moon
    // crosses the night sky the same way. Low sun warms the lit ground (Warm).
    const sunNow = (k) => {
      const DAY = PH[0] + PH[1] + PH[2];   // v249: the sun crosses morning to dusk, the moon the night
      const t = typeof window.__sunT === "number" ? ((window.__sunT % CYC) + CYC) % CYC : dayT(), day = t < DAY, u = day ? t / DAY : (t - DAY) / (CYC - DAY);
      const s = Math.sin(Math.PI * u), dx = 0.2 - 1.15 * Math.cos(Math.PI * u), dy = 0.3 + 0.12 * (1 - s);
      return { SunDX: dx, SunDY: dy, Warm: day ? (1 - s) * (1 - s) * (1 - k) * 0.9 : 0 };
    };
    const cycled = (n) => {
      const g = byLevel[n], day = g === "Helm's Deep" ? looks["Helm's Deep day"] : looks[g] || looks.level;
      if (UNDER[n]) return Object.assign({}, looks[UNDER[n]], { SunDX: 0.25, SunDY: 0.32, Warm: 0 });
      const w = phaseW();
      if (FIXED[g]) {
        const f = looks[g], out = !INSIDE[n] && g !== "Caves" && g !== "Dwarf halls";   // v247: outside Mordor is a little darker at dusk and night
        return Object.assign({}, f, out ? { Night: Math.min(0.95, f.Night + 0.1 * w[2] + 0.3 * w[3]) } : {}, { SunDX: 0.25, SunDY: 0.32, Warm: 0 });
      }
      const lk = mixW([[Object.assign({}, day, MORN), w[0]], [day, w[1]], [Object.assign({}, day, DUSK), w[2]], [Object.assign({}, day, g === "Helm's Deep" ? looks["Helm's Deep"] : NIGHT), w[3]]]);
      return Object.assign({}, lk, sunNow(w[3]));
    };
    let lastTick = 0, lastSave = 0;
    const tick = (playing) => {   // called every 400 ms; counts only time spent playing a level with the page in view
      const now = performance.now(), dt = lastTick ? Math.min(1, (now - lastTick) / 1000) : 0; lastTick = now;
      if (playing && !document.hidden) playT += dt;
      if (now - lastSave > 10000) { lastSave = now; try { localStorage.setItem("rotk-playT", String(Math.round(playT))); } catch (e) {} }
    };
    const under = (n) => !!(UNDER[n] || FIXED[byLevel[n]] && (byLevel[n] === "Caves" || byLevel[n] === "Dwarf halls"));
    return { looks, sunNow, forLevel: (n) => looks[byLevel[n]] || looks.level, cycled, nightness, phaseW, names: byLevel, tick, playTime: () => playT, under };
  })();
  // Which look to use: the level's group while playing (state 1), the menu look on every other screen.
  setInterval(() => {
    try {
      const M = window.__wideM; if (!M || !M._rotk_iwram) return;
      const b = M._rotk_iwram(), st = M.HEAPU8[b + 0x41B0], lv = M.HEAPU8[b + 0x41F8];
      LIGHT_LOOKS.tick(st === 1);
      if (st === 1 && window.__rotkWasMenu !== false && LIGHT_LOOKS.under(lv)) window.__rotkLookSnap = 1;   // v221: back underground, no fade
      window.__rotkWasMenu = st !== 1;
      if (st === 1) window.__rotkLook = LIGHT_LOOKS.cycled(lv);
      else window.__rotkLook = LIGHT_LOOKS.looks.menu;   // menus (title, loading, pause, backpack, stats...) all use the menu look
    } catch (e) {}
  }, 400);
