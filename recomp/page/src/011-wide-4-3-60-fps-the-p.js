//@ module: 011-wide-4-3-60-fps-the-p.js
//@ feature: ---------------- Wide 4:3, 60 fps: the PC app's engine in the page (Jordan, 2026-11-07) ----------------
//@ from: v295 page lines 4717-5020
//@ sets: __keyBusy __keyPump __lastErr __mp __wideLog __wideM
//@ reads: __applyCpu __autoTick __cloudSaved __keepPicture __linkRom __mediaState __p2Tick __preAudio __refindIwram __regionsIn __regionsTrack __seamTurbo __slog
//@ elements: game mpBanner p2Load p2Pick
  // ---------------- Wide 4:3, 60 fps: the PC app's engine in the page (Jordan, 2026-11-07) ----------------
  // The recompiled game from the PC app (gbarecomp), built for browsers without threads (wide/rotk.js + rotk-0/1.wasm,
  // the open Cult-of-GBA BIOS in wide/bios.txt). It shows a 320x240 view: level margins drawn from the game's own
  // block map, HUD moved to the bottom, and an in-between picture on the frames the game repeats.
  // Saves: the account copy (the same one Classic uses) is loaded at the start and kept up to date by the usual backup,
  // and Classic is told to take the account copy next time on this device (as after 2-player).
  async function startWide(game) {
    const say = (t) => { $("mpBanner").textContent = t; $("mpBanner").hidden = !t; };
    document.body.classList.add("wide-view");
    say("Loading the wide-view engine…");
    const loadScript = (src) => new Promise((res, rej) => { const sc = document.createElement("script"); sc.src = src; sc.onload = res; sc.onerror = rej; document.body.appendChild(sc); });
    const b64 = (b) => { let t = ""; for (let i = 0; i < b.length; i++) t += String.fromCharCode(b[i]); return btoa(t); };
    const unb64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
    const slots = (b) => { if (!b || b.length < 0x200) return 0; let n = 0; for (let sl = 0; sl < 4; sl++) { const o = 0x40 + sl * 0x70; for (let k = 0; k < 0x68; k++) if (b[o + k] !== 0 && b[o + k] !== 0xff) { n++; break; } } return n; };
    // The PC ROM: sprites may be placed in the side margins (x up to 383) and below the old bottom edge (y up to 200).
    await window.__regionsIn(game, false);   // v281: what has arrived; the rest goes in while playing (regions.js)
    const rom = game.slice(); window.__regionsTrack(rom);
    const at = (o, hex) => hex.match(/../g).every((b, i) => rom[o + i] === parseInt(b, 16));
    if (rom[0x2F88] === 0x80 && at(0x2F90, "281c403000283edbff2d3cdc")) {
      rom[0x2F88] = 0x84;
      rom.set([0x28, 0x1c, 0x40, 0x30, 0x80, 0x09, 0x06, 0x28, 0x3d, 0xd8, 0xc0, 0x46], 0x2F90);
    }
    const sha = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", rom)), (x) => x.toString(16).padStart(2, "0")).join("");

    // Saved games: the newest of the account copy and this device's last wide-view copy, never one with fewer games.
    let cloudSave = null, cloudAt = 0;
    try {
      const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
      const id = db && user ? await user.id() : null;
      if (id) {
        say("Getting your saved games from your account…");
        const snap = await Promise.race([db.doc("data/users/" + id + "/save-rotk-modded").get(), new Promise((_, r) => setTimeout(() => r(new Error("timeout")), 20000))]);
        const d = snap && snap.exists ? snap.data() : null;
        if (d && d.data) { cloudSave = unb64(d.data); cloudAt = d.at || 0; }
      }
    } catch (e) {}
    let localSave = null, localAt = 0;
    try { const j = JSON.parse(localStorage.getItem("rotk-wide-sav") || "null"); if (j && j.data) { localSave = unb64(j.data); localAt = j.at || 0; } } catch (e) {}
    let save = cloudSave;
    if (localSave && (!save || slots(localSave) > slots(save) || (slots(localSave) === slots(save) && localAt > cloudAt))) save = localSave;

    // P2 game (see wideP2): only when the saved-games file still has both heroes.
    let link = p2Config();
    if (link) { if (!p2SlotInfo(save, link.p1pg | 0)[link.p1] || !p2SlotInfo(save, link.p2pg | 0)[link.p2]) { link = null; try { sessionStorage.removeItem("rotk-p2"); } catch (e) {} } }
    say("Loading the wide-view engine…");
    let M;
    const log = (window.__wideLog = []);
    const pickVw = () => { let vw = 320; try { const r = $("game").getBoundingClientRect(); if (r.width > 0 && r.height > 0) vw = Math.max(240, Math.min(320, Math.round(240 * r.width / r.height / 8) * 8)); } catch (e) {} return vw; };
    // Engines: 1 player (wide/rotk*, createRotk) and the 2-player build (wide/rotk-link*, createRotkLink). Both can be
    // on the page at once, so P2 can join without a reload: the 2-player engine downloads in the background.
    const fetchBin = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(u + " " + r.status); return new Uint8Array(await r.arrayBuffer()); };
    const engCache = {};
    const fetchEngine = (isLink0, isLink = true) =>   // v179: one engine (the 2-player build) for every game
      engCache[isLink] || (engCache[isLink] = (async () => {
      const eng = isLink ? "wide/rotk-link" : "wide/rotk", fn = isLink ? "createRotkLink" : "createRotk";
      const V = isLink ? "?v=350" : "?v=hd2";   // v350: champions (recomp/link/link_main.cpp champ, champpatch.py)   // v301: level-script hooks (tools/levelscripts)   // v281: rotk_rom (region data while playing)   // v279: save on exit compiled in (autosavefuncs)   // v247: big maps in tile-set zones (BMP2)   // v243: big-map stubs compiled in (tools/bigmap)   // v236: faster engine build + rotk_smooth   // Backpack (2026-11-12): solo engine with the compare record / HD Backpack cursor; link unchanged   // v172: faster 2-player engine (ALU yield fast path, web-link-alu), 2026-11-12   // v169: solo Backpack page 2 (web-backpack2 engine) + faster 2-player engine in 3 parts (web-link-speed), 2026-11-11   // v163 solo + link: rolled regenerating quiver sizes (arrows-sized engines, graphics thread build 2026-11-10);   // v160 solo + link: regenerating arrows refill to 99 (arrows-99 engines, graphics thread build 2026-11-10);   // v156 solo: web-solo-2 = extra sprite tiles + 251 sprites (needs the bigsprites ROM step above), engine thread 2026-11-10;   // v155 solo: v150 + skin hook (graphics thread, 2026-11-10);   // v150 solo: rebuilt with the CPU speed setting (engine thread, 2026-11-10)
        // engine build: a new build gets new names, so a phone never mixes an old .js with new .wasm
      if (!window[fn]) await loadScript(eng + ".js" + V);
      const nParts = isLink ? 3 : 2;   // the 2-player engine is too big for two artifact files (v169)
      const [parts, toml] = await Promise.all([Promise.all(Array.from({ length: nParts }, (_, i) => fetchBin(eng + "-" + i + ".wasm" + V))), fetch(isLink ? "wide/game-link.txt" : "wide/game.txt").then((r) => r.text())]);
      const wasm = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); { let o = 0; for (const p of parts) { wasm.set(p, o); o += p.length; } }
      return { wasm, toml, create: window[fn] };
    })().catch((e) => { delete engCache[isLink]; throw e; }));
    let biosP = null;
    const getBios = () => biosP || (biosP = fetch("wide/bios.txt").then((r) => r.text()).then((t) => unb64(t.trim())));
    const makeEngine = async (linkCfg, saveBytes) => {
      const [e, bios] = await Promise.all([fetchEngine(!!linkCfg), getBios()]);
      const linkVw = pickVw();
      const motion30 = (() => { try { return $("motion-30").checked; } catch (x) { return false; } })();
      // Motion setting (Jordan, 2026-11-08): Original 30 turns the in-between pictures off (set before the engine reads its environment).
      const m = await e.create({ wasmBinary: e.wasm, noInitialRun: true, onAbort: (w) => { try { window.__lastErr = "engine abort: " + String(w).slice(0, 200); log.push(window.__lastErr); } catch (x) {} }, preRun: [(mm) => { if (motion30) mm.ENV.GBARECOMP_SMOOTH = "0"; if (linkCfg) Object.assign(mm.ENV, { ROTK_LINK: "1", ROTK_LINK_ROM: "/data/game.gba", ROTK_LINK_BIOS: "/data/bios.bin", ROTK_LINK_SAVE0: "/data/saves/rotk-modded.sav", ROTK_LINK_SAVE1: "/data/saves/rotk-modded.sav", ROTK_LINK_VW: String(linkVw) }); }], print: (t) => { log.push(t); if (log.length > 200) log.shift(); }, printErr: (t) => { log.push(t); if (log.length > 200) log.shift(); } });
      // v179: a 1-player game on the one engine looks like the old 1-player engine to the rest of the page.
      if (!linkCfg) for (const k of Object.keys(m)) if (k.startsWith("_rotk_link_")) delete m[k];
      m.FS.mkdir("/data"); m.FS.mkdir("/data/saves");
      if (linkCfg) await window.__regionsIn(rom);   // v281: 2-player games take all region data before they start
      const romE = linkCfg ? window.__linkRom(rom) : rom;
      const shaE = linkCfg ? Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", romE)), (x) => x.toString(16).padStart(2, "0")).join("") : sha;
      m.FS.writeFile("/data/game.gba", romE); m.FS.writeFile("/data/bios.bin", bios);
      // View width to match the shape of the game area (Jordan, 2026-11-08): levels are 240 tall, and as wide as the area's
      // shape allows (240 to 320, in steps of 8), so the level fills the space without stretching. Chosen when the game starts.
      // 2 players: full wide view too (Jordan, 2026-11-08: "P2 back to full wide screen smooth"; v103's 240 view is gone).
      const vw = linkVw;
      log.push("view width " + vw);
      m.FS.writeFile("/data/game.toml", e.toml.split("dd6d504c587ce487c983968f4f01748457b30ed8").join(shaE).replace(/^view_width = \d+$/m, "view_width = " + vw));
      if (saveBytes && slots(saveBytes)) m.FS.writeFile("/data/saves/rotk-modded.sav", saveBytes);
      m.FS.chdir("/data");
      return m;
    };
    try {
      say("Starting…");
      M = await makeEngine(link, save);
    } catch (e) {
      // Classic is hidden from the menu (Jordan, 2026-11-09) and stays only as this backup: if Wide can't load, the
      // game starts in Classic (the emulator) instead.
      log.push(String(e)); try { window.__slog && window.__slog("wide failed to load, Classic instead: " + String(e).slice(0, 80)); } catch (e2) {}
      say("The wide view couldn't load, so this game is in the classic view.");
      try { $("view-classic").checked = true; const sc = document.createElement("script"); sc.src = "emu/loader.js"; document.body.appendChild(sc); } catch (e2) {}
      setTimeout(() => say(""), 6000);
      return;
    }

    const H = WideHost;
    H.keepAspect = false;
    document.body.classList.add("wide-view");
    const cv = document.createElement("canvas"); cv.width = 960; cv.height = 720; cv.id = "mpCanvas"; $("game").appendChild(cv);
    H.canvas = cv; H.nativeView = () => M._rotk_native_view(); H.viewHeld = () => M._rotk_view_held ? M._rotk_view_held() : 0;
    // Sharp HD (WebGL2) when the phone has it, plain pixels otherwise.
    let gl = null; try { gl = cv.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, preserveDrawingBuffer: !!window.__keepPicture }); } catch (e) {}
    H.sharp = gl ? makeSharpHD(gl) : null;
    const refit = () => { H.fitDue = true; }; window.addEventListener("resize", refit); window.addEventListener("orientationchange", refit);
    try { new ResizeObserver(refit).observe($("game")); } catch (e) {}
    if (H.sharp) cv.style.imageRendering = "auto";
    if (!H.sharp) {
      if (gl) { const c2 = document.createElement("canvas"); c2.width = 960; c2.height = 720; c2.id = "mpCanvas"; cv.replaceWith(c2); H.canvas = c2; }
      H.ctx = H.canvas.getContext("2d");
    }
    const ac = window.__preAudio || null;
    if (ac) {
      try {
        const lp = ac.createBiquadFilter(), gain = ac.createGain();
        lp.type = "lowpass"; lp.frequency.value = 7200; gain.gain.value = 1.1; lp.connect(gain); gain.connect(ac.destination);
        H.audio = ac; H.out = lp; H.gain = gain; ac.resume().catch(() => {});
      } catch (e) {}
    }
    let held = 0, boot = null;
    // While the P2 game starts, the page presses P1's buttons (boot) and the player's own buttons wait.
    // Written straight to the engine (not on the next picture) so both games get their buttons on the same frame.
    const setBoot = (k) => { boot = k; H.keys = 1023 & ~(boot === null ? kShown : boot); try { H.st("keys", H.keys); } catch (e) {} };
    const readSave = () => { try { return M.FS.readFile("/data/saves/rotk-modded.sav"); } catch (e) { return null; } };
    // v223 (Jordan: "buttons are unresponsive"): the game reads the buttons once a game tick (30 a second). A quick tap
    // that went down and up between two reads never reached it, more often when the phone fell behind. Now each button
    // change waits until the game has had a tick with the one before it (queued per button), and changes are written
    // to the engine at once instead of on the next picture.
    let kShown = 0; const kSt = {};
    const kTick = () => { try { const H8 = M.HEAPU8, a = M._rotk_iwram() + 0x41A4; return (H8[a] | H8[a + 1] << 8 | H8[a + 2] << 16 | H8[a + 3] << 24) >>> 0; } catch (e) { return -1; } };
    // A press lasts 2 game ticks (B 3: the game only swings when B was down for 2 of its reads - a 40-55 ms tap did
    // nothing, measured), a let-go 1 tick. Without the tick count (menus): pictures or time.
    const kReady = (s) => { if (s.t === null) return true; const need = s.v ? (s.b === 2 ? 3 : 2) : 1, t = kTick();
      return (t >= 0 && ((t - s.t) >>> 0) >= need) || H.frames - s.pic >= 2 * need + 1 || performance.now() - s.ms > 40 * need + 40; };
    const kApply = () => { if (boot !== null) return; H.keys = 1023 & ~kShown; try { H.st("keys", H.keys); } catch (e) {} };
    const kSet = (b, v, s) => { kShown = v ? (kShown | b) : (kShown & ~b); s.v = v; s.t = kTick(); s.pic = H.frames; s.ms = performance.now(); };
    const keyEv = (b, v) => {
      held = v ? (held | b) : (held & ~b);
      const s = kSt[b] || (kSt[b] = { b, v: 0, t: null, pic: 0, ms: 0, q: [] });
      const last = s.q.length ? s.q[s.q.length - 1] : (kShown & b ? 1 : 0);
      if (last === v) return;
      if (!s.q.length && kReady(s)) { kSet(b, v, s); kApply(); return; }
      s.q.push(v); if (s.q.length > 4) s.q.splice(0, 2);   // very fast tapping: drop the oldest tap
    };
    const kPump = () => {
      let ch = false;
      for (const k in kSt) { const s = kSt[k], b = +k; if (s.q.length && kReady(s)) { kSet(b, s.q.shift(), s); ch = true; } }
      if (ch) kApply();
    };
    window.__keyPump = kPump;
    window.__keyBusy = (b) => !!(kShown & b) || !!(kSt[b] && kSt[b].q.length);   // the game still sees (or will see) b down
    const fake = {
      started: true,
      Module: { get HEAPU8() { return M.HEAPU8; }, AL: null },
      gameManager: {
        simulateInput: (p, id, v) => { const b = LIBRETRO_TO_GBA[id]; if (!b) return; keyEv(b, v ? 1 : 0); },
        getFrameNum: () => H.frames,
        saveSaveFiles: () => {},
        getSaveFile: readSave,
        getSaveFilePath: () => "", loadSaveFiles: () => {}, restart: () => {}, setVariable: () => {},
        toggleFastForward: () => {}, setFastForwardRatio: () => {},
      },
      changeSettingOption: () => {}, enableShader: () => {}, play: () => { try { ac && ac.resume(); } catch (e) {} },
    };
    window.__mp = { iwram: () => M._rotk_iwram(), frame: () => H.frames, M, wide: true };
    window.EJS_emulator = fake;
    const draw = () => { kPump(); H.draw(); requestAnimationFrame(draw); };
    setInterval(kPump, 8);   // v223: queued button changes also go out between pictures
    window.__wideM = M;
    try { window.__applyCpu && window.__applyCpu(); } catch (e) {}
    try { M._rotk_main(); } catch (e) { if (e !== "unwind" && !(e && e.name === "ExitStatus")) { log.push("start: " + e); say("The wide-view engine stopped. Reload the page to play again."); return; } }
    requestAnimationFrame(draw);
    say("");
    try { window.EJS_onGameStart(); } catch (e) {}
    try {
      const keepSave = () => { const b = readSave(); if (b && slots(b) && slots(b) >= slots(save)) try { localStorage.setItem("rotk-wide-sav", JSON.stringify({ data: b64(b), at: Date.now() })); } catch (e) {} };
      // P2 joins in this page (Jordan, 2026-11-08: no reload): start the 2-player engine from the saved games,
      // pause the 1-player one, and point everything at the new engine.
      let p2Ctl = null;
      const join = async (cfg) => {
        const cur = readSave() || save;
        p2Loading(true);
        let M2;
        try { M2 = await makeEngine(cfg, cur); } catch (e) { log.push("join: " + e); p2Loading(false); return false; }
        try { M._rotk_pause(1); } catch (e) {}
        M = M2; H.keepAspect = false; window.__wideM = M; window.__mp = { iwram: () => M._rotk_iwram(), frame: () => H.frames, M, wide: true };
        try { sessionStorage.setItem("rotk-p2", JSON.stringify(cfg)); } catch (e) {}
        try { M._rotk_main(); } catch (e) { if (e !== "unwind" && !(e && e.name === "ExitStatus")) { log.push("join start: " + e); p2Loading(false); say("The 2-player game didn't start. Reload the page to play on."); return false; } }
        [100, 1000, 3000].forEach((t) => setTimeout(() => { try { window.__refindIwram && window.__refindIwram(); } catch (e) {} }, t));
        if (p2Ctl) p2Ctl.dispose();
        p2Ctl = wideP2({ M, H, readSave, save: cur, link: cfg, setBoot, keepSave, join, prefetch: () => fetchEngine(true) });
        return true;
      };
      p2Ctl = wideP2({ M, H, readSave, save: save || new Uint8Array(512), link, setBoot, keepSave, join, prefetch: () => fetchEngine(true) });
    } catch (e) { log.push("p2: " + e); }
    const KEYS = { ArrowUp: 4, ArrowDown: 5, ArrowLeft: 6, ArrowRight: 7, z: 8, x: 0, Enter: 3, v: 2, q: 10, e: 11 };
    const key = (e, v) => {
      let id = KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key]; if (id === undefined) return; e.preventDefault();
      if (id === 0 || id === 8 || id === 10 || id === 11) { const b = document.querySelector('#pad .btn[data-in="' + id + '"]'); if (b && b.__press) { if (!e.repeat) b.__press(v); return; } }
      fake.gameManager.simulateInput(0, id, v);
    };
    window.addEventListener("keydown", (e) => key(e, 1)); window.addEventListener("keyup", (e) => key(e, 0));
    // Keep a copy on this device, and once the account copy is updated tell Classic to take it next time.
    let lastLocal = "", lastCloud = window.__cloudSaved || 0;
    setInterval(() => {
      const b = readSave();
      if (b && slots(b) && slots(b) >= slots(save)) { const t = b64(b); if (t !== lastLocal) { lastLocal = t; try { localStorage.setItem("rotk-wide-sav", JSON.stringify({ data: t, at: Date.now() })); } catch (e) {} } }
      if ((window.__cloudSaved || 0) !== lastCloud) { lastCloud = window.__cloudSaved; try { localStorage.setItem("rotk-mp-newer", "modded"); } catch (e) {} }
    }, 2000);
    // Level loads: the game sets EWRAM 0x0203FFF1 while it builds a level behind a black screen; run fast then
    // (never longer than 4 seconds per load).
    let ffSince = 0, ffFlag = false;
    setInterval(() => {
      let flag = false;
      try { const e = M._rotk_ewram(); flag = !!e && M.HEAPU8[e + 0x3FFF1] !== 0; } catch (e) {}
      if (flag && !ffFlag) ffSince = performance.now();
      ffFlag = flag;
      H.st("turbo", (flag && performance.now() - ffSince < 4000) || window.__seamTurbo ? 1 : 0);   // v229: also during a door flight
    }, 16);
    // Background play (Jordan, 2026-11-08): the browser stops animation frames while the page is hidden
    // (other tab, minimized window), so a worker clock keeps the game and Auto ticking. Phones suspend
    // pages in the background entirely, so this helps on PC only. Without workers it pauses as before.
    let bgClock = null;
    try { bgClock = new Worker(URL.createObjectURL(new Blob(["setInterval(function () { postMessage(0); }, 16);"], { type: "text/javascript" }))); } catch (e) { bgClock = null; }
    if (bgClock && M._rotk_bg_tick) {
      bgClock.onmessage = () => {
        if (document.visibilityState !== "hidden") return;
        try { M._rotk_bg_tick(); } catch (e) {}
        try { window.__autoTick && window.__autoTick(); } catch (e) {}
        try { window.__p2Tick && window.__p2Tick(); } catch (e) {}
      };
    } else {
      document.addEventListener("visibilitychange", () => { try { M._rotk_pause(document.visibilityState === "hidden" || !$("p2Pick").hidden ? 1 : 0); } catch (e) {} });
    }
    // Play log (private save-log doc): pictures per second, screen refresh, game frames per refresh (0/1/2), picture mode.
    // Lets us see on Jordan's phone what causes stutter without a cable.
    let rafN = 0, rafT0 = performance.now(), fr0 = H.frames, st0 = new Array(12).fill(0), logs = 0;
    const rafCount = () => { rafN++; requestAnimationFrame(rafCount); }; requestAnimationFrame(rafCount);
    setInterval(() => {
      if (document.visibilityState !== "visible" || logs >= 160) { rafN = 0; rafT0 = performance.now(); fr0 = H.frames; return; }
      let st = new Array(12).fill(0); try { const p = M._rotk_tick_stats() >> 2; st = Array.from(M.HEAP32.subarray(p, p + 12)); } catch (e) {}
      let lvl = -1; try { lvl = M.HEAPU8[M._rotk_iwram() + 0x41F8]; } catch (e) {}
      const secs = (performance.now() - rafT0) / 1000, d = st.map((v, i) => v - st0[i]);
      logs++;
      try { window.__slog && window.__slog("wide: " + ((H.frames - fr0) / secs).toFixed(1) + " pics/s, screen " + (rafN / secs).toFixed(1) + " Hz, frames per refresh 0/1/2 " + d.slice(0, 3).join("/") + (d[4] ? ", resets " + d[4] : "") + ", level " + lvl + ", in-between " + d[5] + " (blended " + d[7] + "), skipped " + d[6] + ", big moves " + d[8] + (d[9] || d[10] ? ", new picture every 2/3 frames " + d[9] + "/" + d[10] : "") + ", " + (H.sharp ? (H.plain ? "plain (was too slow)" : "Sharp HD") : "plain (no WebGL2)") + " | sound: " + (() => { try { const a = H.audio, g = H.gain, P = window.__preAudio; let peak = 0; let o = -1; try { o = M.HEAPU8[M._rotk_iwram() + 0x5820]; } catch (e) {} const r = "ctx " + (a ? a.state + " " + a.sampleRate : (P ? "unhooked " + P.state : "none")) + ", gain " + (g ? g.gain.value.toFixed(2) : "-") + ", played " + (H.aPlay || 0) + ", dropped " + (H.aDrop || 0) + ", gaps " + (H.aGaps || 0) + ", skips " + (H.aSkips || 0) + (H.sNode ? " (stream)" : "") + ", ahead " + (a ? (H.audioT - a.currentTime).toFixed(2) : "-") + ", opt " + o + ", session " + ((navigator.audioSession && navigator.audioSession.type) || "-") + ", media " + (window.__mediaState ? window.__mediaState() : "-") + ", peak " + (H.aPeak || 0); H.aPlay = 0; H.aDrop = 0; H.aPeak = 0; return r; } catch (e) { return "err " + e; } })()); } catch (e) {}
      st0 = st; rafN = 0; rafT0 = performance.now(); fr0 = H.frames;
    }, 15000);
  }
  // ---------------- P2 helper (Jordan, 2026-11-08) ----------------
  // A P2 button next to Auto. In the wide view it lists the saved heroes that aren't the one being played; picking one
  // restarts as a 2-player link game (the PC app's engine runs both games side by side): both games load their own
  // slot, and P2 is played by the page like Auto, but it stays on P1's screen: it fights enemies near P1, picks up herbs
  // and food near P1, and otherwise follows P1. Only P1's picture is shown. When P1 saves (pause, Save Game), P2 saves
  // its own slot too, and both slots go into the one saved-games file. Tap P2 again to stop it.
  // Loading screen over the game while P2 joins (Jordan, 2026-11-08: don't show the menus being driven).
  const p2Loading = (on, text) => {
    let el = document.getElementById("p2Load");
    if (!el) { if (!on) return; el = document.createElement("div"); el.id = "p2Load"; el.innerHTML = '<div class="spin"></div><div class="t"></div>'; ($("game") || document.body).appendChild(el); }
    if (on) el.querySelector(".t").textContent = text || "P2 is joining…";
    el.hidden = !on;
    // No sound while P2 joins (Jordan, 2026-11-08).
    try { const g = window.GbrHost && window.GbrHost.gain; if (g) g.gain.value = on ? 0 : 1.1; } catch (e) {}
  };
  // Level select (Jordan, 2026-11-09). Each mission's first level, from the multiplayer path tables (0x08283030: 4 paths of
  // 5 missions, then Moria, Amon Sul, Hornburg, Entwood). Level L's name is TEXT(0x87 + L), its region's TEXT(0x6A + R).
  const LEVELS = [
    ["Path of the King", [[51, "Isengard"], [32, "Dunharrow"], [88, "Paths of the Dead"], [2, "Anduin River"], [25, "Docks"]]],
    ["Path of Rohan", [[109, "Rohan"], [32, "Dunharrow"], [125, "White Mountains"], [93, "Pelennor Battle"], [99, "Pelennor Fields"]]],
    ["Path of the Wizard", [[51, "Isengard"], [113, "Rohan"], [128, "White Mountains"], [97, "Pelennor Battle"], [69, "Minas Tirith"]]],
    ["Path of the Hobbits", [[79, "Morgul"], [117, "Shelob's Lair"], [6, "Cirith Ungol"], [27, "Mount Doom"], [18, "Crack of Doom"]]],
    ["Bonus levels", [[82, "Moria"], [121, "Amon Sul"], [46, "Hornburg"], [37, "Entwood"]]],
    ["Siege", [[45, "Helm's Deep (whole wall, no enemies yet)"]]],
  ];
  // Fills a pick panel with the level list; pick(level, name) runs on a tap.
  const levelList = (panel, add, pick) => {
    LEVELS.forEach(([group, list]) => {
      const g = document.createElement("div"); g.className = "lv-group"; g.textContent = group; panel.appendChild(g);
      list.forEach(([lv, name], i) => add((group === "Bonus levels" || group === "Siege" ? "" : (i + 1) + ". ") + name, () => pick(lv, name)));
    });
  };
  // Takes a game straight to a level: the game's own level change (pending state 1, mode 5, level), as when a save loads.
  const warpTo = (H8, iw, lv) => {
    const w32 = (o, v) => { for (let i = 0; i < 4; i++) H8[iw + o + i] = (v >>> (8 * i)) & 255; };
    w32(0x41F8, lv); w32(0x41F4, 5); w32(0x41F0, 0x81);
  };
  const P2_HEROES = ["Frodo", "Legolas", "Aragorn", "Gandalf", "Eowyn", "Gimli", "Sam", "Smeagol"];
  // Saved-games file: slot k at 0x40 + 0x70 k, stored in 8-byte blocks with each block's bytes reversed.
  const p2HasPage2 = (b) => { if (!b || b.length < 0x200 + 0x40 + 4 * 0x70) return false; const m = String.fromCharCode(...b.slice(512, 520)); return m === "10TXRTOL" || m === "LOTRXT01"; };
  const p2SlotInfo = (b, pg) => {
    const out = [];
    if (pg && !p2HasPage2(b)) return [null, null, null, null];
    for (let k = 0; k < 4; k++) {
      const o = (pg ? 520 : 0x40) + k * 0x70; let used = false;
      if (b && b.length >= 0x200) for (let j = 0; j < 0x60; j++) if (b[o + j]) { used = true; break; }
      out.push(used ? { slot: k, hero: b[o + 0x62] >> 4, level: b[o + 0x5B] + 1 } : null);
    }
    return out;
  };
  const p2Config = () => { try { const j = JSON.parse(sessionStorage.getItem("rotk-p2") || "null"); return j && j.p2 >= 0 && j.p2 < 4 && j.p1 >= 0 && j.p1 < 4 && (j.p1 !== j.p2 || (j.p1pg | 0) !== (j.p2pg | 0)) ? j : null; } catch (e) { return null; } };
