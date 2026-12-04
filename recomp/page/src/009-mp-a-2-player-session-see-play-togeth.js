//@ module: 009-mp-a-2-player-session-see-play-togeth.js
//@ feature: mp: a 2-player session (see "Play together"), or null for solo play.
//@ from: v295 page lines 2942-4571
//@ ewram: 0x3F500
//@ sets: __arrowInfo __arrowL __arrowMode __audioChain __auto __autoTick __bAct __bPick __btLeft __btSec __cloudRestored __cloudSaved __gameState __grab __grabInfo __hitStepLock __iwram __lBlip __lastErr __refindIwram __romBytes __romFull __skCost __slog __slotUndo __stepHit __stepPick __undo __xbPick
//@ reads: __baLeft __dashLeft __forcePlay __freeActive __freeDir8 __freeStick __hdBpOn __keyBusy __lbLeft __mirrorIw __mp __onlineMenu __stickUser __wideHold __wideM
//@ elements: autoBtn bootCover bpBtn pad pageBtn playStatus qsBtn saveNote stage stick tapStart
  // mp: a 2-player session (see "Play together"), or null for solo play.
  function startGame(mp) {
    if (!romBytes) return;
    const mod = mp ? mp.mod : document.querySelector('input[name="mod"]:checked').value;
    let game;
    try {
      game = mp ? mp.game : buildGame(mod);
    } catch (err) {
      setStatus($("playStatus"), err.message, "bad");
      return;
    }
    unlockAudio();
    const names = { none: "rotk-original", modded: "rotk-modded" };
    const file = new File([game], names[mod] + ".gba", { type: "application/octet-stream" });
    document.body.classList.add("playing");
    $("stage").hidden = false;
    goFullscreen();
    window.EJS_player = "#game";
    window.EJS_core = "gba";
    window.EJS_pathtodata = "emu/";
    window.EJS_gameUrl = file;
    window.__romBytes = game.subarray(0, 0x10000);
    window.EJS_gameName = names[mod];
    window.EJS_startOnLoaded = true;
    window.EJS_onGameStart = () => {
      const emu = window.EJS_emulator;
      // Apply the chosen graphics filter even on the very first run.
      try { emu.changeSettingOption("shader", gfx); emu.enableShader(gfx); } catch (e) {}
      // Frame blending made moving things look fuzzy (Jordan, 2026-11-06), so make sure it is off even if a past visit saved it.
      try { emu.changeSettingOption("mgba_interframe_blending", "OFF"); emu.gameManager.setVariable("mgba_interframe_blending", "OFF"); } catch (e) {}
      try { emu.changeSettingOption("menu-bar-button", "hidden"); } catch (e) {}
      // In-game saves only reach browser storage when the emulator writes its save file, which by default
      // happens every 5 minutes. Write it every 3 seconds and whenever the page is hidden or closed, so a save
      // is never lost by reloading or closing the page right after saving.
      // Sound: the game mixes its music at 16384 Hz in 8 bits, so everything above ~8 kHz is hiss and metallic
      // "mirror" tones, not music. A steep low-pass at 7.2 kHz takes those out, a small bass shelf adds warmth,
      // and a gentle compressor evens the volume. The game's own sound data is untouched.
      const upgradeAudio = () => {
        try {
          const c = emu.Module.AL.currentCtx; if (!c || !c.gain || c.__hq) return !!(c && c.__hq);
          const ac = c.audioCtx, lp = (q) => { const f = ac.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 7200; f.Q.value = q; return f; };
          const lp1 = lp(0.518), lp2 = lp(0.707), lp3 = lp(1.932), bass = ac.createBiquadFilter(), comp = ac.createDynamicsCompressor(), out = ac.createGain();
          bass.type = "lowshelf"; bass.frequency.value = 140; bass.gain.value = 3;
          comp.threshold.value = -20; comp.knee.value = 12; comp.ratio.value = 2.5; comp.attack.value = 0.01; comp.release.value = 0.25;
          out.gain.value = 1.25;
          c.gain.disconnect(); c.gain.connect(lp1); lp1.connect(lp2); lp2.connect(lp3); lp3.connect(bass); bass.connect(comp); comp.connect(out); out.connect(ac.destination);
          c.__hq = true; window.__audioChain = { lp1, lp2, bass, comp, out }; return true;
        } catch (e) { return false; }
      };
      const audioTry = setInterval(() => { if (upgradeAudio()) clearInterval(audioTry); }, 500);
      setTimeout(() => clearInterval(audioTry), 30000);
      // Cloud copy of the save (Jordan lost a save when the browser's storage was cleared, 2026-11-06).
      // Each signed-in player's save is kept privately on their account. If this browser has no save
      // (storage cleared, new phone, other app), the cloud copy is put back and the game restarts with it.
      // A blank save is never uploaded, so an empty browser can't overwrite the good copy.
      const blank = (b) => !b || !b.length || b.every((x) => x === 0xff) || b.every((x) => x === 0);
      // Saved games in use: the save has 4 slots of 0x70 bytes from 0x40; an empty slot is all zeros up to
      // its 0x68 marker. A game that starts with no save formats one with 4 empty slots, which is not "blank",
      // and that empty save once replaced Jordan's backup (2026-11-06). A save with fewer saved games than the
      // backup is never uploaded, and the backup is put back over it. (Modded play can't delete saves, so
      // the count only goes up.)
      const usedSlots = (b) => {
        if (!b || b.length < 0x40 + 4 * 0x70 || blank(b)) return 0;
        let n = 0;
        for (let sl = 0; sl < 4; sl++) { const o = 0x40 + sl * 0x70; for (let k = 0; k < 0x68; k++) if (b[o + k] !== 0) { n++; break; } }
        return n;
      };
      let cloudUsed = 0;
      const b64 = (b) => { let t = ""; for (let i = 0; i < b.length; i++) t += String.fromCharCode(b[i]); return btoa(t); };
      const unb64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
      let cloudDoc = null, cloudReady = false, lastUp = null, upBusy = false;
      const readLocal = () => { try { return emu.gameManager.getSaveFile(false); } catch (e) { return null; } };
      // The account copy is read until it arrives (Jordan's saves looked gone, 2026-11-07, when that read took over
      // 10 seconds once: the page gave up and never put them back). Each try waits up to 10 s, then tries again,
      // for up to 10 minutes. Nothing is uploaded until it has been read, so the account copy stays safe meanwhile.
      // Saved games went missing on the phone again (2026-11-07 03:56) with the account copy intact, so the page now
      // says what it is doing, checks that a restore really took, and keeps a short private log (doc save-log).
      const note = (t, ms) => { const n = $("saveNote"); if (!n) return; n.textContent = t; n.hidden = !t; clearTimeout(note.t); if (ms) note.t = setTimeout(() => { n.hidden = true; }, ms); };
      const logs = [];
      const slog = (ev) => { logs.push([Date.now(), ev]); if (logs.length > 40) logs.shift(); try { if (cloudDoc) logDb?.doc(logPath).set({ ua: navigator.userAgent.slice(0, 120), events: logs.slice() }).catch(() => {}); } catch (e) {} };
      window.__slog = slog;
      // Freeze clues (v167, Jordan 2026-11-11: the 2-player game stopped in Helm's Deep): the last page error is kept and
      // goes into the play log with "engine stopped".
      window.addEventListener("error", (e) => { try { window.__lastErr = String(e.message || e.error || "error").slice(0, 200); } catch (x) {} });
      window.addEventListener("unhandledrejection", (e) => { try { window.__lastErr = "promise: " + String(e.reason && (e.reason.message || e.reason)).slice(0, 200); } catch (x) {} });
      let logDb = null, logPath = "";
      note("Getting your saved games from your account…");
      const restoreInto = (bytes) => {
        const fs = emu.gameManager.FS, path = emu.gameManager.getSaveFilePath();
        try { fs.mkdirTree(path.slice(0, path.lastIndexOf("/"))); } catch (e) {}
        fs.writeFile(path, bytes);
        emu.gameManager.loadSaveFiles();
        emu.gameManager.restart();
      };
      const cloudStart = async (attempt) => {
        try {
          const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
          if (!db || !user) throw new Error("account not ready");
          const id = await user.id(); if (!id) throw new Error("no user id");
          logDb = db; logPath = "data/users/" + id + "/save-log";
          cloudDoc = db.doc("data/users/" + id + "/save-" + (names[mod] || "rotk").replace(/[^\w-]/g, "_"));
          let snap;
          try { snap = await Promise.race([cloudDoc.get(), new Promise((_, r) => setTimeout(() => r(new Error("timeout")), 10000))]); }
          catch (e) { slog("read timeout " + attempt); if (attempt < 60) { setTimeout(() => cloudStart(attempt + 1), Math.min(10000, 1000 * (attempt + 1))); } return; }
          const cloud = snap.exists ? snap.data() : null;
          try { emu.gameManager.saveSaveFiles(); } catch (e) {}
          const local = readLocal();
          let mpNewer = false; try { mpNewer = localStorage.getItem("rotk-mp-newer") === mod; } catch (e) {}
          const cloudBytes = cloud && cloud.data ? unb64(cloud.data) : null;
          cloudUsed = usedSlots(cloudBytes);
          if (cloudBytes && !window.__mp && (blank(local) || usedSlots(local) < cloudUsed || (mpNewer && usedSlots(local) <= cloudUsed))) {
            try { localStorage.removeItem("rotk-mp-newer"); } catch (e) {}
            const bytes = cloudBytes;
            if (!blank(bytes)) {
              slog("restore: phone had " + usedSlots(local) + ", account has " + cloudUsed);
              restoreInto(bytes);
              lastUp = cloud.data; window.__cloudRestored = true;
              // Check it took: if the game still shows fewer saved games a few seconds later, put them back again.
              let tries = 0;
              const verify = () => {
                try { emu.gameManager.saveSaveFiles(); } catch (e) {}
                const now = usedSlots(readLocal());
                if (now >= cloudUsed) { slog("restore ok (" + now + ")"); note("Your saved games are back.", 4000); return; }
                tries++; slog("restore check " + tries + ": only " + now);
                if (tries <= 3) { restoreInto(bytes); setTimeout(verify, 4000); } else note("Couldn't put your saved games back. Your account copy is safe.", 8000);
              };
              setTimeout(verify, 4000);
            } else note("", 0);
          } else { if (cloud && cloud.data) lastUp = cloud.data; slog("start: phone has " + usedSlots(local) + ", account has " + cloudUsed + (window.__mp ? " (2-player)" : "")); note("", 0); }
          cloudReady = true;
        } catch (e) { slog("error " + (e && e.message)); if (attempt < 60) setTimeout(() => cloudStart(attempt + 1), 5000); else note("", 0); }
      };
      cloudStart(0);
      const backupSave = async () => {
        if (!cloudReady || !cloudDoc || upBusy) return;
        const b = readLocal(); if (blank(b) || usedSlots(b) < cloudUsed) return;
        const t = b64(b); if (t === lastUp) return;
        upBusy = true;
        try { await cloudDoc.set({ data: t, size: b.length, at: Date.now() }); lastUp = t; cloudUsed = usedSlots(b); window.__cloudSaved = Date.now(); } catch (e) {}
        upBusy = false;
      };
      const flushSave = () => { try { if (emu.started) { emu.gameManager.saveSaveFiles(); backupSave(); } } catch (e) {} };
      setInterval(flushSave, 3000);
      document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") flushSave(); });
      window.addEventListener("pagehide", flushSave);
      // Phones can hold the game's sound (and with it the game) until a tap. Offer a clear tap target.
      const ctxs = () => { try { return emu.Module.AL.currentCtx.sources.map((s) => s.gain.context); } catch (e) { return []; } };
      const resume = () => { ctxs().forEach((c) => { try { c.resume(); } catch (e) {} }); try { emu.play && emu.play(); } catch (e) {} };
      $("stage").addEventListener("pointerdown", resume, { passive: true });
      $("tapStart").addEventListener("click", () => { resume(); $("tapStart").hidden = true; });
      // One place decides whether "Tap to start" shows (sound blocked or frames stuck), so it can't blink on and off.
      let stalled = false;
      const check = setInterval(() => { $("tapStart").hidden = !(stalled || ctxs().some((c) => c.state === "suspended")); }, 500);
      setTimeout(() => clearInterval(check), 60000);
      // Joystick -> d-pad (libretro ids: 4 up, 5 down, 6 left, 7 right).
      // In play: 8 directions. In menus (game state is not "gameplay"): 4 directions like the + pad,
      // with repeat while held, since the game's menus move one step per fresh press.
      const stick = $("stick"), base = stick.querySelector(".base"), knob = stick.querySelector(".knob"), slice = stick.querySelector(".slice");
      // Longer pickup reach (Jordan, 2026-11-08): B with a takeable item a little beyond the feet (up to PICK_REACH
      // pixels) walks the hero the last few steps to it and picks it up. Moving the stick stops it. True = B was used.
      const PICK_REACH = 22;
      window.__stepPick = () => {
        if (stepping || !window.__bPick || window.__bPick()) return false;
        const v0 = window.__bPick(false, PICK_REACH); if (!v0) return false;
        stepping = true; const sec0 = sector; let n = 0;
        const gi = (k, on) => { try { emu.gameManager.simulateInput(0, k, on); } catch (e) {} };
        const restore = () => [4, 5, 6, 7].forEach((k) => gi(k, held[k]));
        noL.add("step"); sendL();
        const done = (pick) => {
          restore();
          // The hero settles for a moment before R, or the game can miss it.
          if (pick) { setTimeout(() => gi(11, 1), 70); setTimeout(() => gi(11, 0), 220); }
          setTimeout(() => { stepping = false; noL.delete("step"); sendL(); }, pick ? 270 : 0);
        };
        const tick = () => {
          if (sector !== sec0 || inMenu()) { done(false); return; }
          const v = window.__bPick(false, PICK_REACH + 4);
          if (!v) { done(false); return; }
          if ((Math.abs(v[0]) <= 5 && Math.abs(v[1]) <= 5) || n++ > 20) { done(true); return; }
          const on = []; if (v[0] > 2) on.push(7); if (v[0] < -2) on.push(6); if (v[1] > 2) on.push(5); if (v[1] < -2) on.push(4);
          [4, 5, 6, 7].forEach((k) => gi(k, on.includes(k) ? 1 : 0));
          setTimeout(tick, 33);
        };
        tick(); return true;
      };
      // v223 melee step (Jordan, 2026-11-20): B with no enemy in reach but one a few steps away walks the hero to the
      // nearest one and swings when he gets there. Reach as Moria Auto's hit check (22 x 14 px); up to 38 px more is
      // walked (about 0.4 s). Buttons and the stick angle only, so 1-player, P2 and online all play it the same.
      const HIT_X = 22, HIT_Y = 14, STEP_GAP = 38, FOE_DEAD = new Set([0x11, 0x15, 4, 0x1b, 0x13]);
      let hitStepping = false;
      const foeMem = () => {
        const M = window.__wideM; if (!M || typeof M._rotk_ewram !== "function") return null;
        const H8 = M.HEAPU8, iw = M._rotk_iwram(), ew = M._rotk_ewram();
        const r8 = (a) => a >= 0x03000000 ? H8[iw + (a - 0x03000000)] : H8[ew + (a & 0x3ffff)];
        const r16 = (a) => r8(a) | r8(a + 1) << 8, r32 = (a) => (r8(a) | r8(a + 1) << 8 | r8(a + 2) << 16 | r8(a + 3) << 24) >>> 0;
        return { r8, r16, r32, P: 0x03003C00 + 0x1AC * (r8(0x03003F59) & 1) };
      };
      const foeAlive = (m, p) => m.r32(p + 0x14) === 0x0801b9d1 && !FOE_DEAD.has(m.r8(p + 0x62)) && m.r8(p + 0x63) !== 0x2f && !(m.r32(p + 0xe8) & 2);
      const foeNear = () => {
        const m = foeMem(); if (!m) return null;
        const hero = m.r32(m.P); if (hero >>> 24 !== 2) return null;
        if (m.r8(m.P + 0x19F) === 1) return null;                         // Legolas: his B is the bow
        const st = m.r8(hero + 0x62); if (st !== 1 && st !== 2) return null;   // only from standing or walking
        const x = m.r16(hero + 0xAE), y = m.r16(hero + 0xB2);
        let p = hero, n = 0; while (n++ < 400) { const nx = m.r32(p); if (!nx || nx >>> 24 !== 2) break; p = nx; }
        let best = null, bd = 1e9, inReach = false;
        for (n = 0; p >>> 24 === 2 && n < 400; n++, p = m.r32(p + 4)) {
          if (!foeAlive(m, p)) continue;
          const dx = m.r16(p + 0xAE) - x, dy = m.r16(p + 0xB2) - y;
          if (Math.abs(dx) <= HIT_X && Math.abs(dy) <= HIT_Y) inReach = true;
          const d = Math.hypot(dx, dy * 1.5); if (d < bd) { bd = d; best = { dx, dy, p }; }
        }
        return { m, hero, best, inReach };
      };
      window.__stepHit = (stillDown) => {
        if (stepping || hitStepping || inMenu()) return false;
        { const ab = document.getElementById("autoBtn"); if (ab && ab.classList.contains("on")) return false; }
        let f = null; try { f = foeNear(); } catch (e) {}
        if (!f || !f.best || f.inReach || Math.abs(f.best.dx) > HIT_X + STEP_GAP || Math.abs(f.best.dy) > HIT_Y + 24) return false;
        hitStepping = true; window.__hitStepLock = true;
        const { m, hero } = f, foe = f.best.p, sec0 = sector, t0 = performance.now();
        const gi = (k, on) => { try { emu.gameManager.simulateInput(0, k, on); } catch (e) {} };
        let lastXY = "", still = 0, ended = false;
        const aim = (dx, dy) => {
          const ang = Math.round(Math.atan2(dx, -dy) * 128 / Math.PI + 256) % 256;
          try { window.__freeStick && window.__freeStick(true, ang, true); } catch (e) {}
          let on;
          if (window.__freeActive && window.__freeActive() && window.__freeDir8) on = SECTOR_DIRS[(window.__freeDir8(ang) + 6) % 8];
          else { on = []; if (dx > 2) on.push(7); if (dx < -2) on.push(6); if (dy > 2) on.push(5); if (dy < -2) on.push(4); }
          [4, 5, 6, 7].forEach((k) => gi(k, on.includes(k) ? 1 : 0));
        };
        const finish = () => {
          if (ended) return; ended = true;
          [4, 5, 6, 7].forEach((k) => gi(k, 0));
          gi(0, 1);                                                      // swing (he faces the foe: the stick pointed at it)
          setTimeout(() => {
            window.__hitStepLock = false; hitStepping = false;
            const u = window.__stickUser; try { window.__freeStick && window.__freeStick(!!(u && u[0]), u ? u[1] | 0 : 0, true); } catch (e) {}
            [4, 5, 6, 7].forEach((k) => gi(k, held[k]));
            if (!stillDown()) gi(0, 0);
          }, 90);
        };
        const tick = () => {
          if (ended) return;
          try {
            if (sector !== sec0 || inMenu() || m.r32(m.P) !== hero || !foeAlive(m, foe) || performance.now() - t0 > 650) { finish(); return; }
            const x = m.r16(hero + 0xAE), y = m.r16(hero + 0xB2), dx = m.r16(foe + 0xAE) - x, dy = m.r16(foe + 0xB2) - y;
            if (Math.abs(dx) <= HIT_X - 3 && Math.abs(dy) <= HIT_Y - 3) { finish(); return; }
            const xy = x + "," + y; still = xy === lastXY ? still + 1 : 0; lastXY = xy;
            if (still >= 4) { finish(); return; }                           // a wall in the way: swing from here
            aim(dx, dy);
          } catch (e) { finish(); return; }
          setTimeout(tick, 25);
        };
        tick(); return true;
      };
      const held = { 4: 0, 5: 0, 6: 0, 7: 0 };
      const setDir = (id, on) => { if (held[id] !== on) { held[id] = on; try { emu.gameManager.simulateInput(0, id, on); } catch (e) {} } };
      // Find the GBA's fast RAM inside the emulator's memory, using code the game copies there at boot.
      let iwram = -1;
      const findIwram = () => {
        if (window.__mp) { iwram = window.__mp.iwram(); return; }
        try {
          const heap = emu.Module.HEAPU8, rom = window.__romBytes; if (!heap || !rom) return;
          const A = 0xcd5c, AT = 0x2d30, B = 0xe208, BT = 0x2c30, h32 = new Uint32Array(heap.buffer, 0, heap.length >> 2);
          const w0 = rom[A] | rom[A + 1] << 8 | rom[A + 2] << 16 | (rom[A + 3] << 24 >>> 0), w1 = rom[A + 4] | rom[A + 5] << 8 | rom[A + 6] << 16 | (rom[A + 7] << 24 >>> 0);
          for (let i = 0; i < h32.length - 1; i++) {
            if (h32[i] !== (w0 >>> 0) || h32[i + 1] !== (w1 >>> 0)) continue;
            const b = i * 4 - AT; if (b < 0) continue;
            let ok = true;
            for (let k = 0; k < 64 && ok; k++) ok = heap[b + AT + k] === rom[A + k] && heap[b + BT + k] === rom[B + k];
            if (ok) { iwram = b; return; }
          }
        } catch (e) {}
      };
      const gameState = () => { try { return iwram >= 0 ? emu.Module.HEAPU8[iwram + 0x41B0] : 1; } catch (e) { return 1; } };
      const inMenu = () => !window.__forcePlay && gameState() !== 1;
      let tries = 0; const finder = setInterval(() => { findIwram(); if (iwram >= 0 || ++tries > 20) clearInterval(finder); window.__iwram = iwram; }, 1500);
      window.__refindIwram = () => { findIwram(); window.__iwram = iwram; };   // the wide engine changed (P2 joined)
      window.__gameState = gameState;
      let origin = null, pid = null, menuDir = 0, repeatT = null, sector = -1;
      // Slice 0 = right, then clockwise: down-right, down, down-left, left, up-left, up, up-right.
      const SECTOR_DIRS = [[7], [7, 5], [5], [5, 6], [6], [6, 4], [4], [4, 7]];
      const setSector = (sec, fa) => {
        try { window.__freeStick && window.__freeStick(sec >= 0 && fa !== undefined, fa | 0); } catch (e) {}
        sector = sec; const on = sec >= 0 ? SECTOR_DIRS[sec] : [];
        [4, 5, 6, 7].forEach((id) => setDir(id, on.includes(id) ? 1 : 0));
        slice.classList.toggle("on", sec >= 0); if (sec >= 0) slice.style.transform = "rotate(" + (90 + sec * 45) + "deg)";
      };
      const stopRepeat = () => { clearTimeout(repeatT); repeatT = null; };
      const menuPress = (id) => {
        if (menuDir === id) return;
        stopRepeat(); [4, 5, 6, 7].forEach((k) => setDir(k, k === id ? 1 : 0)); menuDir = id;
        if (!id) return;
        const pulse = () => { setDir(id, 0); repeatT = setTimeout(() => { setDir(id, 1); repeatT = setTimeout(pulse, 130); }, 60); };
        repeatT = setTimeout(pulse, 380);
      };
      const home = () => { base.style.left = "50%"; base.style.top = "50%"; knob.style.transform = ""; };
      stick.addEventListener("pointerdown", (e) => {
        if (pid !== null) return;
        pid = e.pointerId; stick.setPointerCapture(pid); e.preventDefault();
        const r = stick.getBoundingClientRect(); origin = { x: e.clientX, y: e.clientY };
        base.style.left = (e.clientX - r.left) + "px"; base.style.top = (e.clientY - r.top) + "px";
      });
      stick.addEventListener("pointermove", (e) => {
        if (e.pointerId !== pid) return;
        let dx = e.clientX - origin.x, dy = e.clientY - origin.y; const d = Math.hypot(dx, dy);
        const k = d > 40 ? 40 / d : 1; knob.style.transform = "translate(" + dx * k + "px," + dy * k + "px)";
        if (inMenu()) {
          // A real + pad: one direction at a time, back to centre (or lift) to press again.
          if (sector >= 0) setSector(-1);
          if (d < 14) { menuPress(0); return; }
          menuPress(Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 7 : 6) : (dy > 0 ? 5 : 4));
          return;
        }
        if (menuDir) { stopRepeat(); menuDir = 0; }
        // The base trails the thumb, so reversing direction takes a short move, not a trip back across the pad.
        if (d > 44) { const pull = (d - 44) / d; origin.x += dx * pull; origin.y += dy * pull; dx -= dx * pull; dy -= dy * pull;
          const r = stick.getBoundingClientRect(); base.style.left = (origin.x - r.left) + "px"; base.style.top = (origin.y - r.top) + "px"; }
        const dd = Math.hypot(dx, dy);
        if (dd < 10) { setSector(-1); return; }
        if (window.__freeActive && window.__freeActive()) {
          const fa = Math.round(((Math.atan2(dx, -dy) * 128 / Math.PI) + 256)) % 256;   // 0 = up, clockwise
          setSector((window.__freeDir8(fa) + 6) % 8, fa);
          slice.style.transform = "rotate(" + (fa * 360 / 256) + "deg)";
          return;
        }
        // 8 equal 45-degree slices (Jordan, 2026-11-06). The current slice is kept until the thumb is 4 degrees
        // into the next one, so it doesn't flicker on a border.
        const ang = (Math.atan2(dy, dx) * 180 / Math.PI + 360) % 360; // 0 = right, 90 = down
        let sec = Math.round(ang / 45) % 8;
        if (sector >= 0 && sec !== sector) { const off = Math.abs(((ang - sector * 45 + 540) % 360) - 180); if (off < 22.5 + 4) sec = sector; }
        setSector(sec);
      });
      const up = (e) => { if (e.pointerId !== pid) return; pid = null; stopRepeat(); menuDir = 0; setSector(-1); home(); };
      stick.addEventListener("pointerup", up); stick.addEventListener("pointercancel", up);
      // A thumb dragged over another button (Select) could lose the stick's capture on phones, so the lift went to
      // that button and the stick stayed held (Jordan, 2026-11-06). Catch the lift anywhere, and when capture is lost.
      stick.addEventListener("lostpointercapture", up);
      window.addEventListener("pointerup", up, true); window.addEventListener("pointercancel", up, true);
      // Last resort: once no finger is on the screen, nothing can be held.
      const allUp = (e) => { if (e.touches && e.touches.length) return; if (pid !== null) up({ pointerId: pid }); document.querySelectorAll("#pad .btn[data-in].on").forEach((b) => b.__release && b.__release()); };
      document.addEventListener("touchend", allUp, true); document.addEventListener("touchcancel", allUp, true);
      // Stop iOS from treating a held thumb as a long press (magnifier, selection) on the controls.
      $("pad").addEventListener("touchstart", (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
      // Skills toggle (Jordan, 2026-11-06): instead of holding L, tap Skills once and A, B and R use the
      // Quick Skill Select skills (the game's own L + A/B/R); tap again for normal buttons. While it is on the
      // page holds L for the game during play only, never in menus. Turning it on also switches on the game's
      // Quick Skill Select option (saved bit 3 at 0x03005820, hero flag bit 1 at hero + 0x19A for both heroes).
      // Skills are always on now (Jordan, 2026-11-08): the Skills button became Undo, and Quick Skill Select is gone from the
      // game's Options menu. While Auto plays it presses L itself, so the page lets go of L then.
      let qsOn = true, qsHeld = false, lTouch = false, lCast = false, stepping = false;
      // Who wants L let go right now (v166): "b" while B is down, "grab" during Grab, "step" while walking to an item. Before v166
      // this was one flag, so a quick second B press (or Grab while B was held) had a late timer give L back while B was down,
      // and the game read L + B as a Quick Skill: B cast the skill on L (Jordan, 2026-11-11).
      const noL = new Set();
      let bDown = false, bPressT = 0, bFreeT = 0;
      // L is held while Quick Skill is on, while the L button is down, or while L casts B's skill; never while B is pressed
      // (B always swings or picks up, Jordan 2026-11-08).
      const sendL = () => { try { emu.gameManager.simulateInput(0, 10, (qsHeld || lTouch || lCast) && !noL.size ? 1 : 0); } catch (e) {} };
      // A flick of GBA L (let go or pressed for a moment, then back): Legolas's next quiver in 2-player games (v124).
      window.__lBlip = () => { try { emu.gameManager.simulateInput(0, 10, (qsHeld || lTouch || lCast) && !noL.size ? 0 : 1); } catch (e) {} setTimeout(sendL, 110); };
      const qsOption = () => { if (emu.gameManager.mpQs) { emu.gameManager.mpQs(); return; } try { const h = emu.Module.HEAPU8; if (iwram < 0) return; h[iwram + 0x5820] |= 8; h[iwram + 0x3D9A] |= 2; h[iwram + 0x3F46] |= 2; [0x5820, 0x3D9A, 0x3F46].forEach((o) => { try { window.__mirrorIw && window.__mirrorIw(o); } catch (e) {} }); } catch (e) {} };
      const qsSync = () => { const want = qsOn && !inMenu() && !(window.__auto && window.__auto.on); if (want && iwram >= 0) qsOption(); if (want !== qsHeld) { qsHeld = want; sendL(); } };
      setInterval(qsSync, 100);
      // Skill icons under A, B and R (Jordan, 2026-11-07). In play, read the local hero's Quick Skill Select slots:
      // local player 0x03003F59, hero struct 0x03003C00 + 0x1AC * player, hero id +0x19F, slots +0x191 (A) +0x192 (B)
      // +0x193 (R), active skill levels +0x16A. A slot shows only once its skill has been learned.
      const skIcons = [...document.querySelectorAll("#pad .sk")].sort((a, b) => a.dataset.slot - b.dataset.slot);   // A, B's skill (on L), R
      const skPos = (v) => (v[1] * 20) + "% " + (v[0] * 100 / 7).toFixed(3) + "%";   // sheet: 6 skills across, 8 heroes down
      // Used skills (Jordan, 2026-11-08): the pressed skill's icon turns black. If the game took Spirit for it and it's a
      // skill that lasts a while (times from the Skills page text, at the skill's level), a countdown runs on the button
      // and the icon stays black until it ends; otherwise it comes back after a moment.
      const SK_DUR = { 0: { 3: [5, 2], 4: [10, 5] }, 1: { 4: [2.5, 0.5] }, 2: { 3: [5, 5] }, 3: { 0: [10, 0] },
        4: { 1: [10, 2], 2: [10, 0] }, 5: { 2: [3, 2], 3: [3, 2] }, 6: { 2: [2, 2] }, 7: { 2: [1.5, 0.5] } };
      let skPend = null; const skActive = new Map();
      const skillPressed = (btn, v) => {
        if (!btn || !v) return;
        try { const h = emu.Module.HEAPU8, P = heroPtr(); skPend = { btn, v, sp0: h[P + 0x17E] | h[P + 0x17F] << 8, lv: h[P + 0x16A + v[1]] << 24 >> 24, t: performance.now() }; } catch (e) { return; }
        btn.classList.add("used");
      };
      const skDone = (btn) => { btn.classList.remove("used"); const c = btn.querySelector(".cd"); if (c) c.remove(); skActive.delete(btn); };
      setInterval(() => {
        const now = performance.now();
        if (skPend) {
          let sp = skPend.sp0; try { const h = emu.Module.HEAPU8, P = heroPtr(); sp = h[P + 0x17E] | h[P + 0x17F] << 8; } catch (e) {}
          const { btn, v, lv } = skPend;
          if (skPend.sp0 - sp > 3) {
            skPend = null;
            const d = SK_DUR[v[0]] && SK_DUR[v[0]][v[1]], secs = d ? d[0] + d[1] * Math.max(0, lv - 1) : 0;
            if (secs > 0) {
              let c = btn.querySelector(".cd"); if (!c) { c = document.createElement("b"); c.className = "cd"; btn.appendChild(c); }
              skActive.set(btn, { end: now + secs * 1000, total: secs * 1000 });
            } else setTimeout(() => { if (!skActive.has(btn) && !btn.__qd) btn.classList.remove("used"); }, 500);
          } else if (now - skPend.t > 900) { if (!skActive.has(btn) && !btn.__qd) btn.classList.remove("used"); skPend = null; }
        }
        for (const [btn, a] of skActive) {
          const left = a.end - now; if (left <= 0 || inMenu()) { skDone(btn); continue; }
          const c = btn.querySelector(".cd"); if (!c) continue;
          c.textContent = String(Math.ceil(left / 1000)); c.style.setProperty("--p", (left / a.total).toFixed(3));
        }
      }, 100);
      [["b-a", 0], ["b-r", 2]].forEach(([c, k]) => {
        const b = document.querySelector("#pad ." + c);
        if (b) b.addEventListener("pointerdown", () => { const el = skIcons[k]; if (document.body.classList.contains("qs-on") && el && el.classList.contains("show")) skillPressed(b, el.__v); });
      });
      setInterval(() => {
        if (xCast) return;  // an extra skill button is borrowing the R slot for a moment
        let st = null;
        try {
          const h = emu.Module.HEAPU8;
          if (iwram >= 0 && h && !inMenu()) {
            const pl = h[iwram + 0x3F59] & 1, P = iwram + 0x3C00 + 0x1AC * pl, hero = h[P + 0x19F];
            if (hero < 8) st = [0, 1, 2].map((k) => { const s = h[P + 0x191 + k]; const lv = s < 6 ? (h[P + 0x16A + s] << 24 >> 24) : 0; return lv > 0 ? [hero, s] : null; });
          }
        } catch (e) {}
        let sp = -1; try { const h = emu.Module.HEAPU8, P = heroPtr(); sp = h[P + 0x17E] | h[P + 0x17F] << 8; } catch (e) {}
        const short = (v) => { if (!v || sp < 0 || !window.__skCost) return false; const c = window.__skCost(v[1]); return c > 0 && sp < c; };
        skIcons.forEach((el, k) => { const v = st && st[k]; el.parentElement.classList.toggle("nosp", short(v)); });
        xBtns.forEach((b, k) => b.classList.toggle("nosp", short(xList[k])));
        skIcons.forEach((el, k) => {
          const v = st && st[k], key = v ? v.join(",") : "";
          if (el.__k === key) return; el.__k = key; el.__v = v; el.classList.toggle("show", !!v); el.parentElement.classList.toggle("has-sk", !!v);
          if (v) el.style.backgroundPosition = skPos(v);
        });
        document.body.classList.toggle("qs-on", qsOn);
        updateExtras();
      }, 250);
      // Extra skill buttons (Jordan, 2026-11-07): each learned active skill that isn't on A, B or R gets a button above A
      // and B. A tap puts that skill in the R slot for a moment, presses the game's own L + R (Quick Skill Select), then
      // puts the R skill back, so the game itself checks Spirit and plays the skill. Solo and Wide only: in a 2-player
      // link game changing memory on one side would split the two games apart. Keys 1, 2, 3 on a PC.
      const xBtns = [...document.querySelectorAll("#pad .xs")];
      const sheet = getComputedStyle(skIcons[0] || document.body).backgroundImage;
      xBtns.forEach((b) => { b.querySelector(".xi").style.backgroundImage = sheet; });
      const linked = () => !!(window.__mp && !window.__mp.wide);
      const xLinked = () => linked() && !(window.__mp && window.__mp.sync);   // v180: online games have them too
      let xList = [];
      const heroPtr = () => { const h = emu.Module.HEAPU8; const pl = h[iwram + 0x3F59] & 1; return iwram + 0x3C00 + 0x1AC * pl; };
      function updateExtras() {
        let list = [];
        try {
          const h = emu.Module.HEAPU8;
          if (iwram >= 0 && h && !inMenu() && !xLinked()) {
            const P = heroPtr(), hero = h[P + 0x19F];
            if (hero < 8) {
              const slots = [h[P + 0x191], h[P + 0x192], h[P + 0x193]];
              for (let s = 0; s < 6 && list.length < 3; s++) if ((h[P + 0x16A + s] << 24 >> 24) > 0 && !slots.includes(s) && !(hero === 3 && s === 2) && !(xCast && xCast.skill === s)) list.push([hero, s]);
              if (xCast) list = xList.slice(0, 3).filter((v) => v);  // keep the buttons steady while a skill is going off
            }
          }
        } catch (e) {}
        // Legolas (Jordan, 2026-11-08): his L button puts on the next quiver, so the skill L cast gets its own button.
        let x4 = null;
        try { if (window.__arrowMode && window.__arrowMode()) { const h = emu.Module.HEAPU8, P = heroPtr(), s = h[P + 0x192]; if (s < 6 && (h[P + 0x16A + s] << 24 >> 24) > 0) x4 = [h[P + 0x19F], s]; } } catch (e) {}
        if (xCast) x4 = xList[3] || null;
        list = list.slice(0, 3); while (list.length < 3) list.push(null); list.push(x4);
        xList = list;
        const key = list.map((v) => (v ? v.join(",") : "-")).join(";");
        if (key === updateExtras.key) return; updateExtras.key = key;
        xBtns.forEach((b, k) => {
          const v = list[k]; b.classList.toggle("show", !!v);
          if (v) b.querySelector(".xi").style.backgroundPosition = skPos(v);
        });
        document.body.classList.toggle("has-xs", list.some((v) => v));
        document.body.classList.toggle("has-x4", !!x4);
      }
      let xCast = null;
      const castExtra = (k) => {
        const v = xList[k]; if (!v || xCast || inMenu() || xLinked()) return;
        let P, h;
        try { h = emu.Module.HEAPU8; P = heroPtr(); } catch (e) { return; }
        const skill = v[1], old = h[P + 0x193];
        xCast = { skill };
        qsOption();
        h[P + 0x193] = skill; try { window.__mirrorIw && window.__mirrorIw(P + 0x193 - iwram); } catch (e) {}
        const btn = xBtns[k]; btn.classList.add("on"); skillPressed(btn, v);
        if (bDown) try { emu.gameManager.simulateInput(0, 0, 0); } catch (e) {}
        try { emu.gameManager.simulateInput(0, 10, 1); } catch (e) {}
        setTimeout(() => { try { emu.gameManager.simulateInput(0, 11, 1); } catch (e) {} }, 70);
        setTimeout(() => { try { emu.gameManager.simulateInput(0, 11, 0); } catch (e) {} sendL(); btn.classList.remove("on"); if (bDown) setTimeout(() => { if (bDown) try { emu.gameManager.simulateInput(0, 0, 1); } catch (e) {} }, 40); }, 200);
        setTimeout(() => {
          try { const h2 = emu.Module.HEAPU8, P2 = heroPtr(); if (h2[P2 + 0x193] === skill) { h2[P2 + 0x193] = old; try { window.__mirrorIw && window.__mirrorIw(P2 + 0x193 - iwram); } catch (e) {} } } catch (e) {}
          xCast = null; updateExtras.key = null; updateExtras();
        }, 420 + (window.__mp && window.__mp.sync && window.__mp.net ? (window.__mp.net().delay + 6) * 17 : 0));
      };
      xBtns.forEach((b, k) => b.addEventListener("pointerdown", (e) => { e.preventDefault(); e.stopPropagation(); castExtra(k); }));
      // Quick Drop's cooldown on its button (Jordan, 2026-11-11: "no timer"). The game keeps the cooldown itself (EWRAM 0x0203F500
      // + 4 * player = game tick when it ends, ticks at 0x030041A4, 30 a second; tools/orcslots/crossbow.c); the button turns dark
      // and counts down the seconds left, the same look as the timed skills.
      const qdEw = () => { try { const mp = window.__mp; if (mp && mp.ewram) return mp.ewram(); if (mp && mp.M && mp.M._rotk_ewram) return mp.M._rotk_ewram(); } catch (e) {} return iwram >= 0x40000 ? iwram - 0x40000 : -1; };
      setInterval(() => {
        let left = 0, total = 60;
        try {
          const h = emu.Module.HEAPU8;
          if (iwram >= 0 && h && !inMenu()) {
            const pl = h[iwram + 0x3F59] & 1, P = iwram + 0x3C00 + 0x1AC * pl, ew = qdEw();
            if (h[P + 0x19F] === 0 && ew >= 0) {
              const u32 = (o) => (h[o] | h[o + 1] << 8 | h[o + 2] << 16 | h[o + 3] << 24) >>> 0;
              const d = (u32(ew + 0x3F500 + 4 * pl) - u32(iwram + 0x41A4)) >>> 0;
              if (d && d <= 1800) { left = d / 30; total = 60 - 7 * (Math.max(1, Math.min(5, h[P + 0x172])) - 1); }
            }
          }
        } catch (e) {}
        let btLeft = 0; try { btLeft = window.__btLeft ? window.__btLeft() : 0; } catch (e) {}
        const cdOf0 = (v) => !v || v[0] !== 0 ? null : v[1] === 2 && left > 0 ? [left, total] : v[1] === 1 && btLeft > 0 ? [btLeft, window.__btSec || 2.5] : null;
        let lbLeft = 0; try { lbLeft = window.__lbLeft ? window.__lbLeft() : 0; } catch (e) {}
        let dashLeft = 0; try { dashLeft = window.__dashLeft ? window.__dashLeft() : 0; } catch (e) {}
        let baLeft = 0; try { baLeft = window.__baLeft ? window.__baLeft() : 0; } catch (e) {}
        const cdOf = (v) => v && v[0] === 3 && v[1] === 0 && lbLeft > 0 ? [lbLeft, 20] : v && v[0] === 3 && v[1] === 3 && baLeft > 0 ? [baLeft, 15] : v && v[0] === 3 && v[1] === 4 && dashLeft > 0 ? [dashLeft, 4] : cdOf0(v);   // Lightning Blade cooldown (v203)
        const btns = skIcons.map((el) => [el.parentElement, el.classList.contains("show") ? cdOf(el.__v) : null]).concat(xBtns.map((b, k) => [b, cdOf(xList[k])]));
        for (const [btn, cd] of btns) {
          if (!btn) continue;
          if (cd) {
            btn.__qd = true; btn.classList.add("used");
            let c = btn.querySelector(".cd"); if (!c) { c = document.createElement("b"); c.className = "cd"; btn.appendChild(c); }
            c.textContent = String(Math.ceil(cd[0])); c.style.setProperty("--p", Math.min(1, cd[0] / cd[1]).toFixed(3));
          } else if (btn.__qd) { btn.__qd = false; if (!skActive.has(btn)) { btn.classList.remove("used"); const c = btn.querySelector(".cd"); if (c) c.remove(); } }
        }
      }, 200);
      window.addEventListener("keydown", (e) => { const k = "1234".indexOf(e.key); if (k >= 0 && e.key.length === 1 && !e.repeat) castExtra(k); });
      // Auto mode for the Moria bonus map (Jordan, 2026-11-08). A button at the top left turns it on: the hero walks to the
      // nearest enemy (around walls, using the level's own collision map) and uses the main attack (B), picks up herbs and
      // food, turns the game's Auto Healing option on, and picks up gear only when it beats what the hero wears (gear the
      // hero can't wear is skipped, unless the only reason is the level). It visits the level's enemy triggers so every
      // wave appears, and turns itself off once no enemies are left. Solo and Wide only, like the extra skill buttons.
      (() => {
        const MORIA = 82, ENEMY_UPD = 0x0801b9d1, ITEM_UPD = 0x0802f131, TRIG_UPD = 0x0802ed21;
        // Pots and barrels (smash with B), chests (open with R) and the Spirit Shrine (R opens its shop; herbs are its third tab).
        const POT_UPD = 0x08046125, CHEST_UPD = 0x08014a3d, SHOP_UPD = 0x080200c9;
        const DEAD = new Set([0x11, 0x15, 4, 0x1b, 0x13]);
        const btn = $("autoBtn"), note = $("saveNote");
        let moriaLvl = false;
        let on = false, ew = -1, H8 = null, grid = null, gridT = 0, queue = [], qUntil = 0, keysDown = new Set();
        let picks = {}, lastHp = 0, hurtAt = 0, itemTriesT = 0, hist = [], stuck = 0, tries = new Map(), blocked = new Map(), skip = new Map(), macro = null, noEquip = new Set(), shrineAt = [1385, 1214], shopT = 0, shopNear = 30, shopDone = false, known = null, fresh = new Set(), dropOff = false, lastLog = 0, idleSince = 0, unreachSince = 0, userUntil = 0, oldHeal = null, lastSeen = 0, kills = 0;
        const rom = () => window.__romFull;
        const heap = () => emu.Module.HEAPU8;
        const findEw = () => {
          try { if (window.__mp && window.__mp.ewram) return window.__mp.ewram(); if (window.__mp && window.__mp.wide && window.__mp.M._rotk_ewram) return window.__mp.M._rotk_ewram(); } catch (e) {}
          return iwram >= 0x40000 ? iwram - 0x40000 : -1;
        };
        const at = (a) => ((a >>> 24) === 3 ? iwram + (a & 0x7fff) : (a >>> 24) === 2 ? ew + (a & 0x3ffff) : -1);
        const r8 = (a) => { const o = at(a); return o >= 0 ? H8[o] : 0; };
        const r16 = (a) => { const o = at(a); return o >= 0 ? H8[o] | H8[o + 1] << 8 : 0; };
        const r32 = (a) => { const o = at(a); return o >= 0 ? (H8[o] | H8[o + 1] << 8 | H8[o + 2] << 16 | H8[o + 3] << 24) >>> 0 : 0; };
        // In a P2 game the same change is made in P2's game too (window.__mirrorIw), so the two games stay identical.
        const w8 = (a, v) => { const o = at(a); if (o >= 0) { H8[o] = v; if ((a >>> 24) === 3) try { window.__mirrorIw && window.__mirrorIw(a & 0x7fff); } catch (e) {} } };
        const rr8 = (a) => rom()[a - 0x08000000];
        const rr32 = (a) => { const R = rom(), o = a - 0x08000000; return (R[o] | R[o + 1] << 8 | R[o + 2] << 16 | R[o + 3] << 24) >>> 0; };
        const playerAddr = () => 0x03003C00 + 0x1AC * (r8(0x03003F59) & 1);
        const pos = (p) => [r16(p + 0xae), r16(p + 0xb2)];
        const inMoria = (menuOk) => { try { if (iwram < 0 || linked()) return false; if (menuOk) return true; if (inMenu()) return false; ew = findEw(); H8 = heap(); return ew >= 0 && r8(0x030041F8) === MORIA && r32(playerAddr()) >>> 24 === 2; } catch (e) { return false; } };
        // Items: 32-bit words (category bits 0-3, index 8-15, prefix 16-23, suffix 24-31). Category table at 0x08068F50, 0x28 bytes each.
        const catw = (c, k) => rr32(0x08068F50 + c * 0x28 + 4 * k);
        const iflags = (it) => rr32(catw(it & 15, 8) + 8 * ((it >>> 8) & 255));
        const ipairs = (it) => {
          const c = it & 15, i = (it >>> 8) & 255, pre = (it >>> 16) & 255, suf = it >>> 24, out = [];
          const ents = [catw(c, 0) + 12 * i];
          if (pre !== 255 && c !== 7) ents.push(catw(c, 2) + 12 * pre);
          if (suf !== 255) ents.push(catw(c, 5) + 12 * suf);
          for (const e of ents) for (let k = 3; k < 11; k += 2) { const s = rr8(e + k); if (s !== 0x5a) out.push([s, rr8(e + k + 1) << 24 >> 24]); }
          return out;
        };
        const wstat = (s) => s <= 6 ? 3 : s <= 12 ? 0.5 : s <= 15 ? 2 : s === 16 ? 1 : s <= 21 ? 1.5 : s === 22 ? 0.3 : s === 23 ? 0.2 : s === 46 ? 1 : 0.4;
        const score = (it) => ipairs(it).reduce((t, [s, v]) => t + wstat(s) * v, 0);
        const slotOf = (f) => { for (let s = 0; s < 8; s++) if (f & (1 << (18 + s))) return s; return -1; };
        const empty = (it) => (it & 15) === 15;
        // Level an item needs (same sums as the game's own function at 0x0802D2F8); the hero may wear it up to its level + 1.
        const reqLevel = (it) => {
          const c = it & 15, i = (it >>> 8) & 255, pre = (it >>> 16) & 255, suf = it >>> 24, f = iflags(it);
          let r = rr8(catw(c, 0) + 12 * i + 2);
          if (f & 0x80) r += 5; if (f & 0x100) r += 5;
          if (pre !== 255 && c !== 7) { r += rr8(catw(c, 2) + 12 * pre + 2) >> 1; const pf = rr32(catw(c, 3) + 4 * pre); r += 5 * !!(pf & 1) + 5 * !!(pf & 2); }
          if (suf !== 255) { r += rr8(catw(c, 5) + 12 * suf + 2); const sf = rr32(catw(c, 6) + 4 * suf); r += 5 * !!(sf & 1) + 5 * !!(sf & 2); }
          if (f & 0x10000) r = 1;
          return r & 255;
        };
        // Gear this hero can wear in some slot (level not checked): returns the slot, or -1.
        const gearSlot = (P, it) => {
          if (empty(it) || (it & 15) === 7) return -1;
          const f = iflags(it); if (f & 0x10000) return -1;               // backpack-only item
          let hero = r8(P + 0x19F); if (hero === 6) hero = 0;
          if (hero >= 6 || !(f & (0x04000000 << hero))) return -1;        // this hero can't wear it
          const s = slotOf(f); if (s < 0) return -1;
          const wpn = r32(P + 0x40), sh = r32(P + 0x44);
          if (s === 2 && !empty(wpn) && (iflags(wpn) & 0x20000)) return -1;  // shield while holding a two-handed weapon
          if (s === 1 && (f & 0x20000) && !empty(sh)) return -1;             // two-handed weapon while holding a shield
          return s;
        };
        const packFull = (P) => { for (let k = 0; k < 8; k++) if (empty(r32(P + 0x5c + 4 * k))) return false; return true; };
        // Legolas's arrow slots (tools/orcslots): arrows go on him with no quiver worn, onto a matching worn quiver, or into a
        // matching or empty arrow slot before the backpack (not in 2-player games).
        const sameArrows = (a, b) => (a & 15) === 7 && (a & 0xFF00FFFF) === (b & 0xFF00FFFF) && !(a & 0x800000) && ((a >>> 16) & 255) < 99;
        const arrowRoom = (P, w) => {
          if ((w & 15) !== 7 || r8(P + 0x19F) !== 1 || (r8(0x03004144) & 0x20)) return false;
          const worn = r32(P + 0x44); if ((worn & 15) !== 7 || sameArrows(worn, w)) return true;
          const pl = (P - 0x03003C00) / 0x1AC;
          for (let k = 0; k < 2; k++) { const a = r32(0x0203F2A0 + 8 * pl + 4 * k); if ((a & 15) !== 7 || sameArrows(a, w)) return true; }
          return false;
        };
        // Least valuable backpack item that may be thrown away for something better (runes and the like are kept).
        const cheapest = (P) => { let b = -1, bs = 1e9; for (let k = 0; k < 8; k++) { const it = r32(P + 0x5c + 4 * k); if (empty(it) || (it & 15) === 7) continue; const sc = score(it); if (sc < bs) { bs = sc; b = k; } } return [b, bs]; };
        const wanted = (P, it) => {
          const s = gearSlot(P, it); if (s < 0) return false;
          let best = empty(r32(P + 0x3c + 4 * s)) ? -1e9 : score(r32(P + 0x3c + 4 * s));
          for (let k = 0; k < 8; k++) { const b = r32(P + 0x5c + 4 * k); if (!empty(b) && slotOf(iflags(b)) === s) best = Math.max(best, score(b)); }
          const sc = score(it); if (sc <= best + 0.01) return false;
          return !packFull(P);                                              // never makes room by discarding
        };
        // Backpack gear that a better item of the same kind (worn, or in the backpack and wearable at this level) makes useless.
        // Jordan equips gear by hand, so Auto never equips; it only throws away the weaker copy.
        // Only a copy that Auto just picked up can push an older item out: the older backpack item of the same
        // kind that is weaker than the new one is thrown away. Worn gear and anything else are never touched.
        const toDiscard = (P) => {
          return -1;  // Jordan (2026-11-08): Auto never throws anything away.
          const lvl = r8(P + 0x19C) + 1;
          for (let k = 0; k < 8; k++) {
            const it = r32(P + 0x5c + 4 * k); if (noEquip.has(it) || fresh.has(it)) continue;
            const s = gearSlot(P, it); if (s < 0) continue;
            for (let j = 0; j < 8; j++) { if (j === k) continue; const b = r32(P + 0x5c + 4 * j);
              if (fresh.has(b) && gearSlot(P, b) === s && reqLevel(b) <= lvl && score(b) > score(it) + 0.01) return k; }
          }
          return -1;
        };
        const packNow = (P) => { const a = []; for (let k = 0; k < 8; k++) a.push(r32(P + 0x5c + 4 * k)); return a; };
        // After a discard exactly the chosen slot must be empty and every other slot unchanged; if not, the menu
        // cursor was somewhere else, so Auto stops discarding for this run instead of risking more items.
        const checkDrop = (P, before, k) => { const now = packNow(P);
          const ok = empty(now[k]) && now.every((x, j) => j === k || x === before[j]);
          if (!ok) { dropOff = true; slog("discard touched the wrong slot, Auto stops discarding"); } };
        // Menu macros: button taps sent while the game is in a menu. Backpack grid is 4 x 2 and the cursor starts on slot 0.
        const tapSteps = (id, n) => { const out = []; for (let i = 0; i < (n === undefined ? 1 : n); i++) out.push({ k: [id], ms: 160 }, { k: [], ms: 340 }); return out; };
        const gridSteps = (k) => [...tapSteps(7, k & 3), ...tapSteps(5, k >> 2)];
        const slog = (m) => { try { window.__slog && window.__slog("auto: " + m); } catch (e) {} };
        // Walls: the level's 8x8 collision cells (block map *0x0300206C, cell data *0x03002068); values 1 and 2 block.
        const buildGrid = () => {
          const W = r16(0x03005F90), Hh = r16(0x03005F88), bm = r32(0x0300206C), ct = r32(0x03002068);
          if (!W || !Hh || W > 512 || Hh > 512) return null;
          const bw = W >> 2, cell = new Uint8Array(W * Hh);
          for (let cy = 0; cy < Hh; cy++) for (let cx = 0; cx < W; cx++) {
            const b = r16(bm + 2 * ((cx >> 2) + (cy >> 2) * bw)) & 0xfff, v = r8(ct + (b << 4) + ((cx & 3) | ((cy & 3) << 2))) & 7;
            cell[cx + cy * W] = v === 1 || v === 2 ? 0 : 1;
          }
          const free = new Uint8Array(W * Hh);
          for (let cy = 1; cy < Hh - 1; cy++) for (let cx = 1; cx < W - 1; cx++) { const i = cx + cy * W; free[i] = cell[i] & cell[i - 1] & cell[i + 1]; }
          return { W, H: Hh, free };
        };
        const bfs = (x, y) => {
          const { W, H } = grid, now = performance.now(), prev = new Int32Array(W * H).fill(-2), q = new Int32Array(W * H);
          let free = grid.free;
          if (blocked.size) { free = free.slice(); for (const [c, t] of blocked) { if (t < now) blocked.delete(c); else free[c] = 0; } }
          let qh = 0, qt = 0; const s = (x >> 3) + (y >> 3) * W;
          prev[s] = -1; q[qt++] = s;
          if (!free[s]) for (let r = 1; r <= 3 && qt === 1; r++) for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
            const n = s + dx + dy * W; if (n >= 0 && n < W * H && free[n] && prev[n] === -2) { prev[n] = s; q[qt++] = n; }
          }
          const D = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
          while (qh < qt) {
            const c = q[qh++], cx = c % W, cy = (c / W) | 0;
            for (const [dx, dy] of D) {
              const nx = cx + dx, ny = cy + dy; if (nx < 1 || ny < 1 || nx >= W - 1 || ny >= H - 1) continue;
              const n = nx + ny * W; if (prev[n] !== -2 || !free[n]) continue;
              if (dx && dy && !(free[cx + dx + cy * W] && free[cx + ny * W])) continue;
              prev[n] = c; q[qt++] = n;
            }
          }
          return prev;
        };
        const pathTo = (prev, tx, ty, r) => {
          const { W, H } = grid; let best = -1, bd = 1e9;
          for (let cy = (ty >> 3) - r; cy <= (ty >> 3) + r; cy++) for (let cx = (tx >> 3) - r; cx <= (tx >> 3) + r; cx++) {
            if (cx < 0 || cy < 0 || cx >= W || cy >= H) continue;
            const i = cx + cy * W; if (prev[i] === -2) continue;
            const d = Math.abs(cx * 8 + 4 - tx) + Math.abs(cy * 8 + 4 - ty); if (d < bd) { bd = d; best = i; }
          }
          if (best < 0) return null;
          const path = []; for (let c = best; c >= 0; c = prev[c]) { path.push(c); if (path.length > 20000) break; }
          return path.reverse();
        };
        const entities = () => {
          const out = []; let p = r32(playerAddr()), n = 0;
          while (p && n++ < 400) { const nx = r32(p); if (!nx || nx >>> 24 !== 2) break; p = nx; }
          n = 0; while (p && p >>> 24 === 2 && n++ < 400) { out.push(p); p = r32(p + 4); }
          return out;
        };
        // B picks up too (Jordan, 2026-11-08): with an item at the hero's feet, B works as R unless it can't be taken
        // (gear with a full backpack, a full Kingsfoil pouch); then B swings. Auto and P2 also pick up before swinging.
        const herbRoom = (P, t) => t === 17 ? (r8(P + 0x1AA) >> 4) < 10 : t === 18 ? (r8(P + 0x1AA) & 15) < 10 : true;
        // any = true: is there any item at the hero's feet (R no longer picks up, Jordan 2026-11-08).
        // What B does next to things (Jordan, 2026-11-08), the same for the player, Auto and P2: with a takeable item at
        // the feet (gear with backpack room, food when hurt, herbs with pouch room), an unopened chest (+0x85) or the
        // Spirit Shrine (player only) B works as R; otherwise B swings. rd = memory reader of that game, P = hero struct.
        // any = true: anything of the kind is there (R alone then does nothing).
        // range: how far from the feet an item counts (10 = where the game picks it up). The answer is the item's offset
        // from the hero ([dx, dy], [0, 0] for a chest or the Shrine), or false.
        const bAct = (rd, P, list, shrine, any, range = 10) => {
          const hero = rd.r32(P); if (hero >>> 24 !== 2) return false;
          const at = (p) => [rd.r16(p + 0xae), rd.r16(p + 0xb2)], [x, y] = at(hero);
          for (const p of list) {
            const u = rd.r32(p + 0x14);
            if (u === CHEST_UPD && !rd.r8(p + 0x85)) { const [bx, by] = at(p); if (bx - x >= -18 && bx - x <= 22 && Math.abs(by - y) <= 24) return [0, 0]; continue; }
            if (u === SHOP_UPD) { if (!shrine) continue; const [sx, sy] = at(p); if (Math.abs(sx - x) <= 30 && Math.abs(sy - y) <= 30) return [0, 0]; continue; }
            if (u !== ITEM_UPD || rd.r8(p + 0x63) !== 3) continue;
            const [ix, iy] = at(p); if (Math.abs(ix - x) > range || Math.abs(iy - y) > range) continue;
            const t = rd.r8(p + 0x60), off = [ix - x, iy - y];
            if (any && t >= 15) return off;
            const food = t === 15 || t === 16 || t === 19, hb = rd.r8(P + 0x1AA);
            const pack = () => { for (let k = 0; k < 8; k++) if ((rd.r32(P + 0x5c + 4 * k) & 15) === 15) return true; return false; };
            if (t >= 25 ? pack() : food ? rd.r16(P + 0x17C) < rd.r16(P + 0xD0) : t === 17 ? (hb >> 4) < 10 : t === 18 ? (hb & 15) < 10 : t >= 19) return off;
          }
          return false;
        };
        window.__bAct = bAct;
        // For the Grab button's label: an unopened chest or the Shrine within reach (Open), a full backpack (Full).
        window.__grabInfo = () => {
          try {
            if (iwram < 0 || inMenu()) return null;
            ew = findEw(); H8 = heap(); if (ew < 0) return null;
            const P = playerAddr(), hero = r32(P); if (hero >>> 24 !== 2) return null;
            const [x, y] = pos(hero); let open = false, item = null, itemD = 1e9;
            for (const p of entities()) {
              const u = r32(p + 0x14);
              if (u === CHEST_UPD && !r8(p + 0x85)) { const [bx, by] = pos(p); if (bx - x >= -18 && bx - x <= 22 && Math.abs(by - y) <= 24) { open = true; break; } }
              else if (u === SHOP_UPD) { const [sx, sy] = pos(p); if (Math.abs(sx - x) <= 30 && Math.abs(sy - y) <= 30) { open = true; break; } }
              else if (u === ITEM_UPD && r8(p + 0x63) === 3) { const [ix, iy] = pos(p), d = Math.max(Math.abs(ix - x), Math.abs(iy - y)); if (d <= 22 && d < itemD) { itemD = d; item = p; } }
            }
            // Standing over something (Jordan, 2026-11-08): Grab if it can be taken, Full if not: food only when hurt,
            // herbs unless both herb pouches are full (10 each), gear only with backpack room.
            let full = packFull(P);
            if (item) {
              const t = r8(item + 0x60), hb = r8(P + 0x1AA);
              full = t === 15 || t === 16 || t === 19 ? r16(P + 0x17C) >= r16(P + 0xD0) : t >= 25 ? packFull(P) && !arrowRoom(P, r32(item + 0x88)) : t >= 17 ? (hb >> 4) >= 10 && (hb & 15) >= 10 : false;
            }
            return { open, full };
          } catch (e) { return null; }
        };
        // Grab next to one of Frodo's own crossbows, with nothing else to take, open or talk to, picks it up (Jordan, 2026-11-11):
        // the crossbow goes away and Frodo gets half of Bolt Trap's Spirit back, less a tenth of that for each bolt it fired
        // (an unused one: 50%, after 5 bolts: 25%). The crossbow list is EWRAM 0x0203F360 [player][3] x 8 bytes (object,
        // u16 timer, shots left, reload) and 0x0203F390 [player] = how many; setting the timer to 1 lets the game's own crossbow
        // code take it down next tick (silently, like an old one being replaced). Not in online games: a page write there would
        // split the two games. In a P2 game the same write goes to P2's game too.
        window.__xbPick = () => {
          try {
            if (iwram < 0 || inMenu() || (window.__mp && window.__mp.online && !window.__mp.sync)) return false;
            ew = findEw(); H8 = heap(); if (ew < 0) return false;
            const P = playerAddr(), hero = r32(P); if (hero >>> 24 !== 2 || r8(P + 0x19F) !== 0) return false;
            const g = window.__grabInfo && window.__grabInfo(); if (g && g.open) return false;
            if (bAct({ r8, r16, r32 }, P, entities(), true, true, 22)) return false;
            const pl = r8(0x03003F59) & 1, n = Math.min(3, r8(0x0203F390 + pl)), [x, y] = pos(hero);
            let best = -1, bd = 1e9;
            for (let k = 0; k < n; k++) {
              const e = 0x0203F360 + pl * 24 + k * 8, o = r32(e);
              if (o >>> 24 !== 2 && o >>> 24 !== 3) continue;
              if (r8(o + 0x62) === 4) continue;
              const [ox, oy] = pos(o), d = Math.max(Math.abs(ox - x), Math.abs(oy - y));
              if (d <= 22 && d < bd) { bd = d; best = k; }
            }
            if (best < 0) return false;
            const e = 0x0203F360 + pl * 24 + best * 8, shots = Math.min(10, r8(e + 6));
            const wEw = (a, v) => {   // EWRAM write, in both games when P2 plays
              const mp = window.__mp, M = mp && mp.M;
              if (M && M._rotk_link_on && M._rotk_link_on() && M._rotk_link_ewram) { for (const m of [0, 1]) M.HEAPU8[M._rotk_link_ewram(m) + (a & 0x3ffff)] = v; }
              else H8[at(a)] = v;
            };
            wEw(e + 4, 1); wEw(e + 5, 0);
            const cost = skCostOf(P, 1), back = cost > 0 ? Math.floor(cost * 0.5 * shots / 10) : 0;
            if (back > 0) {
              const sp = Math.min(r16(P + 0xD2) || 0xffff, r16(P + 0x17E) + back);
              w8(P + 0x17E, sp & 255); w8(P + 0x17F, sp >> 8);
            }
            return true;
          } catch (e) { return false; }
        };
        // Bolt Trap waits 3 seconds after each crossbow (Jordan, 2026-11-11: "giving Quick Drop more of a usefulness"). Quick Drop
        // doesn't start the wait and isn't held up by it. The game itself refuses Bolt Trap (no Spirit taken) while Frodo's trap
        // count (hero object + 0x9A, which the crossbow code keeps at 0) is high, so the page sets it to 0x7F for 90 game ticks
        // (3 s at 30 a second, so pausing the game pauses the wait) after a new crossbow shows up in the list, then back to 0.
        // Not in online games (a page write there would split the two games); in a P2 game both games get the same write.
        // v202 (Jordan, 2026-11-20): a new Bolt Trap crossbow takes time to set up before its first bolt: 1.0 s at Bolt Trap
        // level 1, 0.1 s less a level (0.6 s at 5). The page raises its reload counter (list entry + 7, game ticks) as soon
        // as it shows up. The wait between two Bolt Traps is 2.5 s (75 ticks; was 3 s). One-game P2: P2's Frodo
        // (player 1 in game 0) too. Online: each page does its own player (the writes travel with the buttons).
        const BT_TICKS = 75, BT_SEC = BT_TICKS / 30;
        const btSetup = (L) => 30 - 3 * (Math.max(1, Math.min(5, L)) - 1);
        const btSt = [0, 1].map(() => ({ seen: new Set(), obj: 0, end: 0, qd: -1, locked: false }));
        const btWrite = (a, v) => {
          const mp = window.__mp, M = mp && mp.M;
          if (M && M._rotk_link_on && M._rotk_link_on() && M._rotk_link_ewram) { for (const m of [0, 1]) M.HEAPU8[M._rotk_link_ewram(m) + (a & 0x3ffff)] = v; }
          else { const o = at(a); if (o >= 0) H8[o] = v; }
        };
        const btNow = () => r32(0x030041A4);
        const btOne = () => { try { const M = window.__wideM; return !(window.__mp && window.__mp.online) && !!(M && M._rotk_link_is_one && M._rotk_link_is_one()); } catch (e) { return false; } };
        window.__btLeft = (pp) => { try { const st = btSt[pp == null ? r8(0x03003F59) & 1 : pp & 1]; if (!st.locked) return 0; const d = (st.end - btNow()) | 0; return d > 0 ? d / 30 : 0; } catch (e) { return 0; } };
        window.__btSec = BT_SEC;
        setInterval(() => {
          try {
            if (iwram < 0 || (window.__mp && window.__mp.online && !window.__mp.sync)) return;
            ew = findEw(); H8 = heap(); if (ew < 0) return;
            const me = r8(0x03003F59) & 1, now = btNow(), menu = inMenu();
            for (const pl of btOne() ? [0, 1] : [me]) {
              const st = btSt[pl], P = 0x03003C00 + 0x1AC * pl, hero = r32(P);
              if (hero >>> 24 !== 2 || r8(P + 0x19F) !== 0) { st.seen = new Set(); st.obj = 0; st.locked = false; continue; }
              if (hero !== st.obj) { st.obj = hero; st.seen = new Set(); st.locked = false; st.qd = -1; }
              const n = Math.min(3, r8(0x0203F390 + pl)), qd = r32(0x0203F500 + 4 * pl);
              const cur = new Set(); let fresh = false;
              for (let k = 0; k < n; k++) {
                const e = 0x0203F360 + pl * 24 + k * 8, o = r32(e); cur.add(o);
                if (!o || st.seen.has(o) || st.qd < 0 || qd !== st.qd || menu) continue;
                fresh = true;
                // set-up: the crossbow starts with 10 ticks before its first bolt; make it the level's set-up time
                const cd = r8(e + 7), want = btSetup(r8(P + 0x171)) - (10 - cd);
                if (r8(e + 6) === 10 && cd > 0 && want > cd) btWrite(e + 7, Math.min(255, want));
                // v203: Frodo stays bent over the trap (cast animation frame 3) for the set-up time
                const an = r32(hero + 0x24), left = Math.max(cd, want);
                if (r8(hero + 0x62) === 10 && an >= 0x08059514 && an <= 0x08059554 && (an & 15) === 4 && r8(hero + 0x23) <= 8 && left > 9) {
                  btWrite(hero + 0x23, 3); btWrite(hero + 0x20, Math.min(255, left - 8));
                }
              }
              if (fresh) { st.end = (now + BT_TICKS) | 0; st.locked = true; }
              st.seen = cur; st.qd = qd;
              const lock = st.locked && ((st.end - now) | 0) > 0;
              if (!lock) st.locked = false;
              const v = lock ? 0x7F : 0;
              if (r8(hero + 0x9A) !== v && (lock || r8(hero + 0x9A) === 0x7F)) btWrite(hero + 0x9A, v);
            }
          } catch (e) {}
        }, 50);
        // v208 (Jordan, 2026-11-20): the trap turns smoothly in 32 steps toward the foe it will shoot (crossbow.c nearest():
        // closest live foe within 120 x 80 px), one step a game tick, by writing its frame (+0x23; frame k shows facing
        // XB_ORDER[k]). Elven Arrows (type 5) in the arrow slot: every shot is a burst of 3 bolts 2 ticks apart; the page
        // gives back the 2 extra arrows and shots, so a burst costs one of each.
        const XB_ORDER = [0, 4, 8, 12, 16, 20, 24, 28, 2, 6, 10, 14, 18, 22, 26, 30, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31];
        const XB_FRAME = []; XB_ORDER.forEach((f, k) => { XB_FRAME[f] = k; });
        const xbS = new Map(), xbW = [0xFFFFFFFF, 0xFFFFFFFF];
        let xbTick = -1;
        const xbFoe = (o) => {
          const ox = r16s(o + 0xAE), oy = r16s(o + 0xB2); let bd = 1e9, best = null;
          for (let e = r32(0x03002420), n = 0; e >>> 24 === 2 && n < 200; e = r32(e), n++) {
            const f = r32(e + 0xE8) >>> 0;
            if ((f & 0x801000) !== 0x1000 || !(f & 0x10040400)) continue;
            const st = r8(e + 0x62);
            if (st === 0x11 || st === 0x15 || st === 4 || (r8(e + 0x69) & 0x40)) continue;
            const dx = r16s(e + 0xAE) - ox, dy = r16s(e + 0xB2) - oy;
            if (dx < -120 || dx > 120 || dy < -80 || dy > 80) continue;
            const d = dx * dx + dy * dy; if (d < bd) { bd = d; best = [dx, dy]; }
          }
          return best;
        };
        const r16s = (a) => { const v = r8(a) | (r8(a + 1) << 8); return v > 32767 ? v - 65536 : v; };
        const isArrow = (w, t) => (w & 15) === 7 && ((w >>> 8) & 255) === t;
        setInterval(() => {
          try {
            if (iwram < 0 || (window.__mp && window.__mp.online && !window.__mp.sync)) return;
            ew = findEw(); H8 = heap(); if (ew < 0) return;
            const now = btNow(); if (now === xbTick) return;
            const steps = xbTick < 0 ? 1 : Math.max(1, Math.min(4, (now - xbTick) | 0)); xbTick = now;
            const me = r8(0x03003F59) & 1, live = new Set();
            for (const pl of btOne() ? [0, 1] : [me]) {
              const n = Math.min(3, r8(0x0203F390 + pl)), aw = r32(0x0203F2A0 + 8 * pl) >>> 0;
              for (let k = 0; k < n; k++) {
                const e = 0x0203F360 + pl * 24 + k * 8, o = r32(e);
                if (o >>> 24 !== 2 || r8(o + 0x62) === 4 || (r32(o + 0x14) >>> 0) !== 0x08083105 || (r32(o + 0x24) >>> 0) !== 0x080852D0) continue;
                live.add(o);
                let q = xbS.get(o), sh = r8(e + 6);
                if (!q) { q = { f: XB_ORDER[r8(o + 0x23) & 31], shots: sh, vol: 0 }; xbS.set(o, q); }
                if (sh < q.shots) {   // the game just shot
                  if (q.vol > 0) { if (--q.vol > 0) btWrite(e + 7, 2); }
                  else {
                    const pw = xbW[pl] >>> 0;
                    if (sh > 0 && isArrow(pw, 5)) {   // Elven Arrows: 2 more bolts, arrows and shots given back
                      const c = isArrow(aw, 5) ? (aw >>> 16) & 255 : 0, nw = ((pw & 0xFF00FFFF) | (Math.min(255, c + 2) << 16)) >>> 0;
                      for (let i = 0; i < 4; i++) btWrite(0x0203F2A0 + 8 * pl + i, (nw >>> (8 * i)) & 255);
                      sh = Math.min(255, sh + 2); btWrite(e + 6, sh); btWrite(e + 7, 2); q.vol = 2;
                    }
                  }
                }
                q.shots = sh;
                const t = xbFoe(o);
                if (t) {
                  const want = Math.round(Math.atan2(t[0], -(t[1] + 4)) / (2 * Math.PI) * 32) & 31;
                  let d = ((want - q.f + 48) & 31) - 16;
                  q.f = (q.f + Math.sign(d) * Math.min(Math.abs(d), steps) + 32) & 31;
                  q.home = -1;
                } else {   // v212: no foe: sweep 2 facings either side of where it points, like it is searching
                  if (q.home === undefined || q.home < 0) { q.home = q.f; q.sw = 0; q.swT = now; }
                  if (((now - q.swT) | 0) >= 8) { q.swT = now; q.sw = (q.sw + 1) & 7; q.f = (q.home + [0, 1, 2, 1, 0, -1, -2, -1][q.sw] + 32) & 31; }
                }
                const fr = XB_FRAME[q.f];
                if (r8(o + 0x23) !== fr) btWrite(o + 0x23, fr);
              }
              xbW[pl] = r32(0x0203F2A0 + 8 * pl) >>> 0;
            }
            for (const o of xbS.keys()) if (!live.has(o)) xbS.delete(o);
          } catch (e) {}
        }, 8);
        window.__bPick = (any, range) => {
          try {
            if (iwram < 0 || inMenu()) return false;
            ew = findEw(); H8 = heap(); if (ew < 0) return false;
            return bAct({ r8, r16, r32 }, playerAddr(), entities(), true, any, range);
          } catch (e) { return false; }
        };
        // Some enemies are scenery standing inside the walls (no floor around them); those never fight and aren't counted.
        const onFloor = (p) => { const [ex, ey] = pos(p), { W, H, free } = grid, cx = ex >> 3, cy = ey >> 3;
          for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const X = cx + dx, Y = cy + dy; if (X >= 0 && Y >= 0 && X < W && Y < H && free[X + Y * W]) return true; }
          return false; };
        const alive = (p) => !DEAD.has(r8(p + 0x62)) && r8(p + 0x63) !== 0x2f && !(r32(p + 0xe8) & 2);
        // Buttons (libretro ids): 0 B, 11 R, 4 up, 5 down, 6 left, 7 right.
        const setKeys = (ids) => {
          const want = new Set(ids);
          for (const id of keysDown) if (!want.has(id)) { try { emu.gameManager.simulateInput(0, id, 0); } catch (e) {} keysDown.delete(id); }
          for (const id of want) if (!keysDown.has(id)) { try { emu.gameManager.simulateInput(0, id, 1); } catch (e) {} keysDown.add(id); }
        };
        const steer = (x, y, tx, ty) => { const k = []; if (tx - x > 2) k.push(7); if (tx - x < -2) k.push(6); if (ty - y > 2) k.push(5); if (ty - y < -2) k.push(4); return k; };
        const show = (msg, ms) => { note.textContent = msg; note.hidden = false; clearTimeout(show.t); show.t = setTimeout(() => { note.hidden = true; }, ms || 2500); };
        const setHeal = (want) => {
          const P = playerAddr();
          if (want) { if (oldHeal === null) oldHeal = [r8(P + 0x19A) & 1, r8(0x03005820) & 0x10]; w8(P + 0x19A, r8(P + 0x19A) | 1); w8(0x03005820, r8(0x03005820) | 0x10); }
          else if (oldHeal) { if (!oldHeal[0]) w8(P + 0x19A, r8(P + 0x19A) & ~1); if (!oldHeal[1]) w8(0x03005820, r8(0x03005820) & ~0x10); oldHeal = null; }
        };
        const setOn = (v, msg) => {
          if (on === v) return; on = v;
          btn.classList.toggle("on", on); btn.setAttribute("aria-pressed", on ? "true" : "false");
          queue = []; setKeys([]); hist = []; stuck = 0; tries.clear(); blocked.clear(); skip.clear(); noEquip.clear(); shopDone = false; known = null; fresh.clear(); dropOff = false; macro = null; idleSince = unreachSince = 0; kills = 0;
          try { H8 = heap(); ew = findEw(); setHeal(on); } catch (e) {}
          if (msg) show(msg, 3500);
        };
        // Casting: put the skill on the R slot (+0x193), press L + R (the game's Quick Skill Select checks Spirit and
        // plays it), put the old skill back. The Spirit each skill used is remembered; a skill that used none is
        // skipped for a minute (passive, or it can't be used here).
        const skillCost = new Map(), noSkill = new Map();
        let castT = 0;
        // Spirit a skill needs: the game's own table for that hero (ROM pointer at player + 0x1C, 40 bytes per skill, cost at
        // +4), the same number the game checks before playing a Quick Skill (0x080430E8).
        const skCostOf = (P, s) => { const t = r32(P + 0x1C), R = rom(); if (t >>> 24 !== 8 || !R) return -1; const o = t - 0x08000000 + 40 * s; if (s === 1 && R[o] === 0x79 && R[o + 1] === 0x08 && R[o + 2] === 0x04 && R[o + 3] === 0x08) return 10;   // v226: Wisps, cast by the page
          return (R[o] | R[o + 1] | R[o + 2] | R[o + 3]) ? R[o + 4] | R[o + 5] << 8 : -1; };
        // Speed boosts (items with "% Speed", Fleet of Foot, Rohan Sprint; all add to the hero's speed stat at player + 0xD4)
        // make the hero walk faster but the game keeps the walking pictures at their normal pace, so the feet slide
        // (Jordan, 2026-11-08). While the hero walks, the page moves the walk cycle (hero + 0x22, 12 steps) on by the same
        // extra share: +25% speed shows 1 extra step for every 4 the game plays. Measured: speed +25 walks 1.25x as fast,
        // +100 about 1.7x (the game's cap). In steps of 5% up to +75% (Jordan, 2026-11-08). 1 player only (a page write would split linked games).
        let walkA = -1, walkX = -1, walkY = -1, walkAcc = 0; const walkNf = new Map();
        setInterval(() => {
          try {
            if (iwram < 0 || inMenu() || (window.__mp && window.__mp.M && window.__mp.M._rotk_link_on && window.__mp.M._rotk_link_on())) { walkA = -1; return; }
            H8 = heap(); ew = findEw(); if (ew < 0) return;
            const P = playerAddr(), hero = r32(P); if (hero >>> 24 !== 2) { walkA = -1; return; }
            const a = r8(hero + 0x22), x = r16(hero + 0xae), y = r16(hero + 0xb2);
            if (a === walkA) return;
            // v219: the walk's own picture count (animation entry + 0x24 -> + 4 -> byte 6), and the game's own speed (+0xE4)
            const ent = r32(hero + 0x24); let nf = walkNf.get(ent);
            if (nf === undefined) { nf = 12; try { const R = window.__romFull, e = ent - 0x08000000, b = (R[e + 4] | R[e + 5] << 8 | R[e + 6] << 16 | R[e + 7] << 24) - 0x08000000; if (R[b + 6] > 1 && R[b + 6] <= 32) nf = R[b + 6]; } catch (e) {} walkNf.set(ent, nf); }
            const spd = r32(hero + 0xE4) | 0, extra = Math.min(15, Math.max(0, Math.floor((spd / 196608 - 1) * 20 + 0.001))) * 0.05, moved = walkA >= 0 && (x !== walkX || y !== walkY);
            const d = (a - walkA + nf) % nf;
            walkA = a; walkX = x; walkY = y;
            if (!moved || extra <= 0.01 || a >= nf || d < 1 || d > 3) { walkAcc = 0; return; }
            walkAcc += d * extra;
            const add = Math.floor(walkAcc); if (add < 1) return;
            walkAcc -= add; const n = (a + add) % nf;
            w8(hero + 0x22, n); w8(hero + 0x23, n); walkA = n;
          } catch (e) {}
        }, 8);
        window.__skCost = (s) => { try { if (iwram < 0) return -1; H8 = heap(); ew = findEw(); if (ew < 0) return -1; return skCostOf(playerAddr(), s); } catch (e) { return -1; } };
        const pickSkill = (P, now) => {
          const hero = r8(P + 0x19F), sp = r16(P + 0x17E), msp = r16(P + 0xD2) || 1;
          let best = -1, bc = -1;
          for (let s = 0; s < 6; s++) {
            if ((r8(P + 0x16A + s) << 24 >> 24) <= 0) continue;
            const key = hero * 8 + s; if ((noSkill.get(key) || 0) > now) continue;
            const real = skCostOf(P, s), cost = real > 0 ? real : skillCost.has(key) ? skillCost.get(key) : Math.round(msp * 0.3);
            if (sp < cost) continue;
            if (cost > bc) { bc = cost; best = s; }
          }
          return best;
        };
        const castSteps = (P, s, face, now) => {
          const key = r8(P + 0x19F) * 8 + s; let old = 0, sp0 = 0;
          return [{ k: face, ms: 40 }, { k: [10], ms: 80, run: () => { w8(0x03005820, r8(0x03005820) | 8); w8(P + 0x19A, r8(P + 0x19A) | 2); old = r8(P + 0x193); sp0 = r16(P + 0x17E); w8(P + 0x193, s); } },
            { k: [10, 11], ms: 140 }, { k: [10], ms: 60 },
            { k: [], ms: 350, run: () => { if (r8(P + 0x193) === s) w8(P + 0x193, old); const d = sp0 - r16(P + 0x17E); if (d > 3) skillCost.set(key, d); else noSkill.set(key, now + 60000); casts[s] = (casts[s] || 0) + 1; } }];
        };
        let casts = {};
        const decide = (now) => {
          const P = playerAddr(), hero = r32(P), hp = r16(P + 0x17C), mhp = r16(P + 0xD0);
          { const pk = packNow(P); if (!known) known = new Set(pk); for (const it of pk) if (!empty(it) && !known.has(it)) { known.add(it); fresh.add(it); } }
          if (!hero || !hp || hp > 5000) { setKeys([]); return; }                  // knocked out or loading
          if (!grid || now - gridT > 2000) { grid = buildGrid(); gridT = now; if (!grid) return; }
          const [x, y] = pos(hero), list = entities();
          if (list.length < 6) { setKeys([]); return; }                           // level still setting up
          const en = [], items = [], trig = [], boxes = [], shops = [];
          for (const [p, t] of skip) if (t < now) skip.delete(p);
          for (const p of list) {
            const u = r32(p + 0x14);
            if (skip.has(p)) continue;
            if (u === ENEMY_UPD) { if (alive(p) && onFloor(p)) en.push(p); }
            else if (u === ITEM_UPD) { if (r8(p + 0x63) === 3) items.push(p); }
            else if (u === TRIG_UPD && r8(p + 0x63) === 0) trig.push(p);
            else if (u === POT_UPD && r8(p + 0x63) === 0 && onFloor(p)) boxes.push(p);
            else if (u === CHEST_UPD && r8(p + 0x85) === 0 && onFloor(p)) boxes.push(p);    // +0x85 stays 1 once opened
            else if (u === SHOP_UPD && r8(p + 0x60) === 2) shops.push(p);
          }
          if (en.length < lastSeen) kills += lastSeen - en.length; lastSeen = en.length;
          const prev = bfs(x, y);
          const near = (p, d) => { const [ex, ey] = pos(p); return Math.abs(ex - x) + Math.abs(ey - y) < d; };
          // Elite enemies (Jordan, 2026-11-08): the stronger version of an enemy has an even tier byte (+0x60; e.g.
          // tier 2 orc 72 HP next to tier 1 orc 19 HP) or lots of HP (+0x5A); Auto hits and walks to those first.
          const elite = (p) => (r8(p + 0x60) & 1) === 0 || (r16(p + 0x5A) << 16 >> 16) >= 40;
          let tgt = null;
          for (const p of [...en].sort((a, b) => elite(b) - elite(a))) { const [ex, ey] = pos(p); if (Math.abs(ex - x) <= 22 && Math.abs(ey - y) <= 16) { tgt = { kind: "hit", p }; break; } }
          // Picking up beats swinging (Jordan, 2026-11-08): an item at the hero's feet is taken first, unless there's no
          // room for it (then Auto swings).
          for (const p of items) {
            if ((tries.get(p) || 0) > 6) continue;
            const [ix, iy] = pos(p); if (Math.abs(ix - x) > 8 || Math.abs(iy - y) > 8) continue;
            const t = r8(p + 0x60);
            const ok = t === 15 || t === 16 || t === 19 ? hp < mhp : t >= 25 ? (!packFull(P) && wanted(P, r32(p + 0x88))) || arrowRoom(P, r32(p + 0x88)) : t >= 17 && t <= 24 ? herbRoom(P, t) : false;
            if (ok) { tgt = { kind: "pick", p, gear: t >= 25 }; break; }
          }
          const close = en.some((p) => near(p, 70)), low = hp * 10 < mhp * 4;
          // Taking damage = HP went down in the last 3 seconds: then Auto fights and only goes for food that heals.
          if (hp < lastHp) hurtAt = now; lastHp = hp;
          const hurt = now - hurtAt < 3000, fighting = hurt && close;
          const gems = r16(P + 0x184), herbs = r8(P + 0x1AA) >> 4;
          if (!tgt && !close) {
            // Throw away weaker copies (Start, pick it, Discard). Gear is equipped by the player, never by Auto.
            const k = toDiscard(P);
            if (k >= 0) {
              const it = r32(P + 0x5c + 4 * k);
              macro = "discard"; slog("discard weaker " + (it >>> 0).toString(16));
              const before = packNow(P);
              queue = [...tapSteps(3), { k: [], ms: 900 }, ...gridSteps(k), ...tapSteps(8), { k: [], ms: 250 }, ...tapSteps(5), ...tapSteps(8), { k: [], ms: 500 },
                { k: [], ms: 10, run: () => { if (r32(P + 0x5c + 4 * k) === it) { noEquip.add(it); slog("discard failed"); } else checkDrop(P, before, k); } }, ...tapSteps(0), { k: [], ms: 500, end: true }];
              return;
            }
          }
          // Herbs and food (Jordan, 2026-11-08). Ground item types (+0x60, name text 568 + type): 15 fruit, 16 mushrooms,
          // 19 lembas bread are eaten at once (heal); 17/18 dried/fresh Kingsfoil and 20-24 Shire/Elven/Mirkwood/Rivendell/
          // Lothlorien herbs go to the herb pouch. Food is eaten whenever the hero is hurt; while taking damage only food is
          // picked up, and only when it's close or HP is low. Gear only when nothing is fighting the hero.
          if (now - itemTriesT > 20000) { itemTriesT = now; for (const p of items) tries.delete(p); }  // give items another go
          if (!tgt || low) {
            const food = (t) => t === 15 || t === 16 || t === 19, herb = (t) => t === 17 || t === 18 || (t >= 20 && t <= 24);
            let best = null;
            for (const p of items) {
              if ((tries.get(p) || 0) > 6) continue;
              const t = r8(p + 0x60);
              let ok, maxLen = 60;
              if (food(t)) { ok = hp < mhp && (!fighting || low); if (fighting) maxLen = low ? 25 : 12; }
              else if (herb(t)) ok = !fighting;
              else ok = t >= 25 && !close && !hurt && (wanted(P, r32(p + 0x88)) || arrowRoom(P, r32(p + 0x88)));
              if (!ok) continue;
              const [ix, iy] = pos(p);
              if (Math.abs(ix - x) <= 8 && Math.abs(iy - y) <= 8) { best = { kind: "pick", p, gear: t >= 25 }; break; }
              const path = pathTo(prev, ix, iy, 1);
              if (path && path.length < maxLen && (!best || path.length < best.len)) best = { kind: "go", p, len: path.length, path, item: true };
            }
            if (best && (!tgt || best.kind === "pick" || best.len < 12)) tgt = best;   // low HP: food next to the hero beats hitting
          }
          // Pots, barrels and chests: smash or open the ones next to the hero, walk to near ones when no enemy is close.
          if (!tgt && !close) for (const p of boxes) {
            const [bx, by] = pos(p), chest = r32(p + 0x14) === CHEST_UPD;
            if (chest) {
              // A chest opens with R alone (no direction held) from anywhere close: about 20 px left/right of it and 24 px above/below.
              if (bx - x >= -18 && bx - x <= 22 && Math.abs(by - y) <= 24) { tgt = { kind: "open", p }; break; }
            } else if (Math.abs(bx - x) <= 22 && Math.abs(by - y) <= 18) { tgt = { kind: "smash", p }; break; }
          }
          const goBox = (maxLen) => { for (const p of boxes) { const [bx, by] = pos(p); const path = pathTo(prev, bx, by, 2); if (path && path.length < maxLen && (!tgt || path.length < tgt.len)) tgt = { kind: "go", p, len: path.length, path }; } };
          if (!tgt && !close) goBox(40);
          // The Shrine is only in the entity list while the hero is near it, so its spot is remembered (Moria's is at 1385,1214).
          for (const p of shops) shrineAt = pos(p);
          const shopGo = (force) => { if (!shopDone && herbs < 10 && gems >= 50 && now - shopT > 90000) {
            const [sx, sy] = shrineAt;
            if (Math.abs(sx - x) <= shopNear && Math.abs(sy - y) <= shopNear) { if (shops.length) tgt = { kind: "shop", p: shops[0] }; return; }
            const path = pathTo(prev, sx, sy, shopNear < 30 ? 1 : 3); if (!path && now - lastLog > 20000) { lastLog = now; slog("no path to shrine from " + x + "," + y); } if (path && (force || !tgt || path.length < tgt.len)) tgt = { kind: "go", p: "shrine", len: path.length, path };
          } };
          // Low on herbs, or passing close by: go restock first (pots and far enemies wait).
          if (!close && !skip.has("shrine")) {
            const near = Math.abs(shrineAt[0] - x) + Math.abs(shrineAt[1] - y) < 400;
            if (!tgt || tgt.kind === "go") { if (herbs <= 2 || near) shopGo(true); }
          }                       // low on herbs: restock before going on
          // Walk to the nearest enemy, counting an elite as 40 steps nearer than it is.
          if (!tgt) { let bs = 1e9; for (const p of en) { const [ex, ey] = pos(p); const path = pathTo(prev, ex, ey, 2); if (!path) continue; const sc = path.length - (elite(p) ? 40 : 0); if (sc < bs) { bs = sc; tgt = { kind: "go", p, len: path.length, path }; } } }
          if (!tgt) goBox(1e9);
          // Spirit Shrine: buy herbs until the hero carries 10 or the gems run out.
          if (!tgt) shopGo();
          if (!tgt) for (const p of trig) { const [tx, ty] = pos(p); const path = pathTo(prev, tx, ty, 3); if (path && (!tgt || path.length < tgt.len)) tgt = { kind: "go", p, len: path.length, path }; }
          if (!tgt) {
            setKeys([]);
            if (!en.length) { if (!idleSince) idleSince = now; else if (now - idleSince > 3000) { slog("done, kills " + kills); setOn(false, "Auto off: every enemy is gone."); } }
            else { if (!unreachSince) unreachSince = now; else if (now - unreachSince > 20000) setOn(false, "Auto off: can't reach the last " + en.length + " enemies."); }
            queue = [{ k: [], ms: 200 }];
            return;
          }
          idleSince = unreachSince = 0;
          if (tgt.kind === "hit") {
            const [ex, ey] = pos(tgt.p);
            // Skills (Jordan, 2026-11-08): against an elite or two or more enemies close by, cast a learned active
            // skill when there's Spirit for it (Spirit +0x17E, max +0xD2), the dearest one first.
            const group = en.filter((p) => near(p, 56)).length >= 2;
            const sk = (elite(tgt.p) || group) && now - castT > 1200 ? pickSkill(P, now) : -1;
            if (sk >= 0) { castT = now; queue = castSteps(P, sk, steer(x, y, ex, ey), now); return; }
            // B only hits (Jordan, 2026-11-08); things at the feet are taken first by Auto's own Grab (R) steps.
            queue = [{ k: steer(x, y, ex, ey), ms: 40 }, { k: [0], ms: 70 }, { k: [], ms: 70 }];
          } else if (tgt.kind === "pick") {
            tries.set(tgt.p, (tries.get(tgt.p) || 0) + 1);
            { const t = r8(tgt.p + 0x60); picks[t] = (picks[t] || 0) + 1; }
            if (tgt.gear && packFull(P)) {
              // No room: throw away the least valuable backpack item first (Start, pick it, Discard).
              const k = -1;  // never discard to make room (Jordan, 2026-11-08)
              if (k >= 0) {
                const before = packNow(P);
                macro = "discard"; slog("discard " + (r32(P + 0x5c + 4 * k) >>> 0).toString(16) + " for " + (r32(tgt.p + 0x88) >>> 0).toString(16));
                queue = [...tapSteps(3), { k: [], ms: 900 }, ...gridSteps(k), ...tapSteps(8), { k: [], ms: 250 }, ...tapSteps(5), ...tapSteps(8), { k: [], ms: 500 }, { k: [], ms: 10, run: () => checkDrop(P, before, k) }, ...tapSteps(0), { k: [], ms: 500, end: true }];
                return;
              }
            }
            queue = [{ k: [11], ms: 60 }, { k: [], ms: 90 }];
          } else if (tgt.kind === "open") {
            const n = (tries.get(tgt.p) || 0) + 1; tries.set(tgt.p, n);
            if (n > 10) { skip.set(tgt.p, now + 60000); slog("chest gave up at " + x + "," + y + " (chest " + pos(tgt.p).join(",") + ")"); }
            const p = tgt.p;
            queue = [{ k: [], ms: 200 }, { k: [11], ms: 120 }, { k: [], ms: 400 }, { k: [], ms: 10, run: () => { if (r8(p + 0x85)) slog("chest opened"); } }];
          } else if (tgt.kind === "smash") {
            const n = (tries.get(tgt.p) || 0) + 1; tries.set(tgt.p, n);
            if (n > 14) { skip.set(tgt.p, now + 60000); slog("smash gave up at " + x + "," + y); }
            const [bx, by] = pos(tgt.p);
            queue = [{ k: steer(x, y, bx, by), ms: 50 }, { k: [...steer(x, y, bx, by), 0], ms: 80 }, { k: [], ms: 120 }];
          } else if (tgt.kind === "shop") {
            shopT = now; macro = "shop";
            const g0 = gems;
            // R opens the shop, Left moves to the herb tab, A then A (Yes) buys one; repeat until the gems stop going down.
            // Buying goes on only while the herb count goes up, so nothing else gets bought.
            const buy = () => { const before = r8(P + 0x1AA) >> 4; return [...tapSteps(8), { k: [], ms: 200 }, ...tapSteps(8), { k: [], ms: 400 },
              { k: [], ms: 10, run: () => { const h = r8(P + 0x1AA) >> 4; if (h > before && h < 10 && r16(P + 0x184) >= 50) queue.unshift(...buy()); } }]; };
            // If R didn't open the shop (game state 20), stop here and walk right up to the Shrine before trying again.
            const opened = { k: [], ms: 10, run: () => { if ((r32(0x030041B0) & 255) !== 20) { shopT = 0; shopNear = 10; slog("shrine didn't open at " + x + "," + y); queue = [{ k: [], ms: 10, end: true }]; } } };
            queue = [...tapSteps(11), { k: [], ms: 900 }, opened, ...tapSteps(6), { k: [], ms: 300 }, ...buy(), ...tapSteps(0), { k: [], ms: 400 }, ...tapSteps(0), { k: [], ms: 600 },
              { k: [], ms: 10, run: () => { shopNear = 30; if (r16(P + 0x184) < g0) shopDone = true; slog("shrine: spent " + (g0 - r16(P + 0x184)) + " gems, herbs " + (r8(P + 0x1AA) >> 4)); } }, { k: [], ms: 10, end: true }];
          } else {
            const W = grid.W, c = tgt.path[Math.min(3, tgt.path.length - 1)], k = steer(x, y, (c % W) * 8 + 4, ((c / W) | 0) * 8 + 4);
            hist.push([x, y, now]); while (hist.length && now - hist[0][2] > 600) hist.shift();
            if (hist.length > 4 && Math.abs(hist[0][0] - x) + Math.abs(hist[0][1] - y) < 4) {
              stuck++; hist = [];
              // Stuck on the same target again and again: leave it for a while and do something else.
              const n = (tries.get("s" + tgt.p) || 0) + 1; tries.set("s" + tgt.p, n);
              if (n >= 5) { skip.set(tgt.p, now + 30000); tries.delete("s" + tgt.p); if (now - lastLog > 5000) { lastLog = now; slog("stuck at " + x + "," + y + " going to " + (typeof tgt.p === "string" ? tgt.p : pos(tgt.p).join(",")) + ", skipping it for 30 s"); } }
              if (tgt.item) tries.set(tgt.p, (tries.get(tgt.p) || 0) + 1);
              // Mark the cells ahead as blocked for 15 s (a statue or other object the wall map doesn't know about), so the path goes around.
              const here = (x >> 3) + (y >> 3) * W;
              for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const b = c + dx + dy * W; if (b !== here && b >= 0) blocked.set(b, now + 15000); }
              // Something is in the way (often a pot): swing at it, and now and then step aside.
              queue = stuck % 3 ? [{ k, ms: 40 }, { k: [0], ms: 70 }, { k: [], ms: 70 }] : [{ k: [[4], [5], [6], [7]][(Math.random() * 4) | 0], ms: 170 }];
            } else queue = [{ k, ms: 70 }];
          }
        };
        const loop = () => {
          // While a menu macro runs the game is in its menu (the level number reads 0 there), so only the macro keeps going.
          const ok = inMoria(!!macro && on);
          // The Auto button shows in the game's pause menu (Jordan, 2026-11-08) when the level paused is Moria.
          if (ok) moriaLvl = true; else if (!inMenu()) { try { ew = findEw(); H8 = heap(); const lv = iwram >= 0 && gameState() === 1 ? r8(0x030041F8) : 0; if (lv && lv !== MORIA && r32(playerAddr()) >>> 24 === 2) moriaLvl = false; } catch (e) {} }
          btn.hidden = !(moriaLvl && gameState() === 16 && !linked()) && !macro;
          if (!ok) { if (on) { queue = []; macro = null; setKeys([]); } return; }
          if (!on) return;
          const now = performance.now();
          if (now < userUntil) { queue = []; macro = null; setKeys([]); return; }
          if (now < qUntil) return;
          try { if (!queue.length) { macro = null; decide(now); } } catch (e) { queue = []; setKeys([]); return; }
          const step = queue.shift(); if (!step) return;
          if (step.run) { try { step.run(); } catch (e) {} }
          if (step.end) macro = null;
          setKeys(step.k); qUntil = now + step.ms;
        };
        setInterval(loop, 16);
        window.__autoTick = () => { if (document.visibilityState === "hidden") loop(); };
        btn.addEventListener("pointerdown", (e) => { e.preventDefault(); e.stopPropagation(); setOn(!on, on ? "" : "Auto on"); });
        btn.addEventListener("click", (e) => e.preventDefault());
        window.addEventListener("keydown", (e) => { if ((e.key === "o" || e.key === "O") && !e.repeat && (moriaLvl || on)) setOn(!on, on ? "" : "Auto on"); });
        // Touching the controls pauses auto for a moment so the player can take over.
        $("pad").addEventListener("pointerdown", () => { if (on) userUntil = performance.now() + 1500; }, true);
        window.__auto = { get on() { return on; }, get moria() { return moriaLvl; }, set: setOn, kills: () => kills, picks: () => picks, casts: () => casts, costs: () => [...skillCost], get macro() { return macro; } };
      })();
      // Fast-forward through level setup (tools/fastloads.py sets EWRAM 0x0203FFF1 while the screen is black).
      // mGBA keeps IWRAM right after the 256 KB of EWRAM, so EWRAM starts 0x40000 before IWRAM in memory.
      // Never longer than 4 seconds per load, in case the byte is ever left set.
      let ffOn = false, ffFlag = false, ffSince = 0;
      setInterval(() => {
        let flag = false;
        try { if (iwram >= 0x40000) flag = emu.Module.HEAPU8[iwram - 0x40000 + 0x3FFF1] !== 0; } catch (e) {}
        if (flag && !ffFlag) ffSince = performance.now();
        ffFlag = flag;
        const want = flag && performance.now() - ffSince < 4000;
        if (want !== ffOn) { ffOn = want; try { emu.gameManager.setFastForwardRatio(8); emu.gameManager.toggleFastForward(want ? 1 : 0); } catch (e) {} }
      }, 16);
      // In the game's Skills tab (state 0x0F) the Skills button takes a point back instead (Jordan, 2026-11-06): it presses
      // L + Select together for a moment, which the Modded game reads as "refund the skill under the cursor" (tools/skillrefund.py).
      // C on the keyboard does the same. Everywhere else the button is the Quick Skill toggle as before.
      const inSkillsTab = () => !window.__forcePlay && gameState() === 0x0F;
      let refundT = null;
      const refundPulse = () => {
        if (refundT) return;
        try { emu.gameManager.simulateInput(0, 10, 1); emu.gameManager.simulateInput(0, 2, 1); } catch (e) {}
        $("qsBtn").classList.add("on");
        refundT = setTimeout(() => {
          refundT = null;
          try { emu.gameManager.simulateInput(0, 2, 0); } catch (e) {}
          sendL(); $("qsBtn").classList.remove("on");
        }, 140);
      };
      // Undo (Jordan, 2026-11-08; was the Skills toggle). In the Skills tab it takes a skill point back as before. In any other
      // menu it brings back the last item sold or thrown away there (a sale also takes its gems back). Once the menu is
      // closed (back in play), those can't be undone any more. The page watches the hero's 8 worn + 8 backpack slots and
      // gems while a menu is open: an item that leaves the hero (not just moved or worn) is remembered, with the gems that
      // came in at the same moment. A brought-back item goes into the backpack (into its own slot when it was there).
      // Leaving the screen the item went from (back to play, or to the Skills or Attributes tab) forgets it (Jordan, 2026-11-08).
      let undoList = [], undoSnap = null, undoSt = -1, undoFlipT = 0;
      const u32 = (h, o) => (h[o] | h[o + 1] << 8 | h[o + 2] << 16 | h[o + 3] << 24) >>> 0;
      const undoRead = () => { const h = emu.Module.HEAPU8, P = heroPtr(), it = []; for (let k = 0; k < 16; k++) it.push(u32(h, P + 0x3C + 4 * k)); return { P, it, gems: h[P + 0x184] | h[P + 0x185] << 8 }; };
      const undoNote = (msg) => { const n = $("saveNote"); if (!n) return; n.textContent = msg; n.hidden = false; clearTimeout(undoNote.t); undoNote.t = setTimeout(() => { n.hidden = true; }, 2200); };
      setInterval(() => {
        if (iwram < 0 || linked()) { undoList = []; undoSnap = null; return; }
        const st = gameState();
        if (performance.now() < undoFlipT) return;   // the page's own redraw flip (Backpack -> next tab -> Backpack)
        if (st !== undoSt) { undoList = []; undoSnap = null; undoSt = st; }
        if (st === 1 || st === 5 || st === 2 || st === 3 || st === 16 || st === 9) { $("qsBtn").classList.toggle("can", !!(window.__slotUndo && window.__slotUndo.can())); return; }
        let cur; try { cur = undoRead(); } catch (e) { return; }
        if (undoSnap && undoSnap.P === cur.P) {
          const left = cur.it.slice(), gone = [];
          undoSnap.it.forEach((w, k) => { if ((w & 15) === 15) return; const j = left.indexOf(w); if (j >= 0) left[j] = -1; else gone.push([k, w]); });
          const g = cur.gems - undoSnap.gems;
          gone.forEach(([k, w], i) => undoList.push({ k, w, gems: i === 0 && g > 0 ? g : 0 }));
          if (undoList.length > 20) undoList.shift();
        }
        undoSnap = cur;
        $("qsBtn").classList.toggle("can", undoList.length > 0 || inSkillsTab());
      }, 60);
      const undoItem = () => {
        const u = undoList[undoList.length - 1]; if (!u) return false;
        const h = emu.Module.HEAPU8, P = heroPtr();
        let at = u.k >= 8 ? P + 0x3C + 4 * u.k : -1;
        if (at < 0 || (u32(h, at) & 15) !== 15) { at = -1; for (let k = 0; k < 8; k++) { const o = P + 0x5C + 4 * k; if ((u32(h, o) & 15) === 15) { at = o; break; } } }
        if (at < 0) { undoNote("No room in the backpack to bring it back."); return true; }
        const gems = h[P + 0x184] | h[P + 0x185] << 8;
        if (u.gems > gems) { undoNote("Not enough gems left to take the sale back."); return true; }
        undoList.pop();
        for (let b = 0; b < 4; b++) h[at + b] = (u.w >>> (8 * b)) & 255;
        const ng = gems - u.gems; h[P + 0x184] = ng & 255; h[P + 0x185] = ng >> 8;
        try { if (window.__mirrorIw) { for (let b = 0; b < 4; b++) window.__mirrorIw(at - iwram + b); window.__mirrorIw(P + 0x184 - iwram); window.__mirrorIw(P + 0x185 - iwram); } } catch (e) {}
        undoSnap = undoRead();
        // The Backpack screen only redraws its items when it is opened, so the page flips to the next tab and back while
        // the picture stays still and the sound is off (Jordan, 2026-11-08: the flip showed). The list is kept meanwhile.
        if (gameState() === 0x0A) {
          const gi = (k, on) => { try { emu.gameManager.simulateInput(0, k, on); } catch (e) {} };
          undoFlipT = performance.now() + 1500; try { window.__wideHold && window.__wideHold(1500); } catch (e) {}
          gi(11, 1); setTimeout(() => gi(11, 0), 90); setTimeout(() => gi(10, 1), 750); setTimeout(() => { gi(10, 0); sendL(); }, 840);
          setTimeout(() => { undoSnap = undoRead(); undoSt = gameState(); }, 1450);
        } else if (gameState() === 20) {
          // Shrine / shop (Jordan, 2026-11-08: a sold item came back but didn't show): the shop only draws the backpack and
          // gems when it opens, so the page closes it (B) and opens it again (Grab) behind a still picture.
          const gi = (k, on) => { try { emu.gameManager.simulateInput(0, k, on); } catch (e) {} };
          undoFlipT = performance.now() + 2200; try { window.__wideHold && window.__wideHold(1900); } catch (e) {}
          gi(0, 1); setTimeout(() => gi(0, 0), 100);
          [700, 1000, 1300, 1600].forEach((t) => setTimeout(() => { if (gameState() === 1 && window.__grab) { window.__grab(1); setTimeout(() => window.__grab(0), 120); } }, t));
          setTimeout(() => { undoSnap = undoRead(); undoSt = gameState(); }, 2150);
        }
        undoNote(u.gems ? "Sale taken back (" + u.gems + " gems)." : "Item brought back.");
        return true;
      };
      const undo = () => {
        if (window.__slotUndo && window.__slotUndo.can()) { window.__slotUndo.undo(); $("qsBtn").classList.add("on"); setTimeout(() => $("qsBtn").classList.remove("on"), 140); return; }
        if (inSkillsTab()) { refundPulse(); return; }
        if (!inMenu() || !undoItem()) return;
        $("qsBtn").classList.add("on"); setTimeout(() => $("qsBtn").classList.remove("on"), 140);
      };
      window.__undo = undo;
      // Save slot pages and slot Undo (Jordan, 2026-11-08: "a second page of save slots ... so 8 in total"; "undo should also
      // work to undo deleted characters or saved over characters"). The game has room for 4 slots, so page 2 lives in
      // unused GBA memory (tools/orcslots: PAGE 0x0203F000, page-2 headers 0x0203F010, their slot heads 0x0203F1D0) and the
      // page keeps it in this browser and on the player's account (doc save-rotk-modded-page2). The Page button (or R) on
      // the save slot screens flips pages. When a save overwrites a hero, Undo puts that hero back while the save screen or
      // the pause menu is still open; back in play it can't any more.
      (() => {
        const ewOf = () => { try { if (window.__mp && window.__mp.ewram) return window.__mp.ewram(); if (window.__mp && window.__mp.wide && window.__mp.M._rotk_ewram) return window.__mp.M._rotk_ewram(); } catch (e) {} return iwram >= 0x40000 ? iwram - 0x40000 : -1; };
        const H = () => emu.Module.HEAPU8;
        const E = (a) => ewOf() + (a & 0x3ffff), I = (a) => iwram + (a & 0x7fff);
        const PAGE = 0x0203F000, PREADY = 0x0203F001, PGEN = 0x0203F002, UREQ = 0x0203F004, UPAGE = 0x0203F005, USLOT = 0x0203F006,
          SESSPG = 0x0203F007, FLIPREQ = 0x0203F008, ULOCK = 0x0203F00A, ULOCKPG = 0x0203F00B, PBUF = 0x0203F010, UBUF = 0x0203F200,
          SAVED = 0x0203F280, LOCK = 0x0203FFF0, HDRS = 0x03005630, N = 4 * 0x70 + 32;
        const b64 = (b) => { let t = ""; for (let i = 0; i < b.length; i++) t += String.fromCharCode(b[i]); return btoa(t); };
        const unb64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
        const used = (b) => { let n = 0; for (let k = 0; k < 4; k++) { for (let j = 0; j < 0x60; j++) if (b[k * 0x70 + j]) { n++; break; } } return n; };
        let stored = null, storedAt = 0, lastGen = -1, cloud = null, p2Done = false;
        // v124 (Jordan, 2026-11-08: "bigger save file"): the game now uses the 8 KB save chip and keeps page 2 and the
        // arrow slots in the save file itself (tools/orcslots: XSTATE 0x0203F314 = 1). An older save doesn't have them
        // yet (XSTATE = 2): the copies kept here go in as before, then XREQ 0x0203F315 asks the game to write them.
        // The copies here stay as a backup.
        const XSTATE = 0x0203F314, XREQ = 0x0203F315;
        try { const j = JSON.parse(localStorage.getItem("rotk-page2") || "null"); if (j && j.data) { stored = unb64(j.data); storedAt = j.at || 0; } } catch (e) {}
        // Legolas's arrow slots of every save slot (both pages): AKEEP 0x0203F2D0 (64 bytes), kept like page 2
        // (doc save-rotk-modded-arrows); AGEN counts the game's writes, AREADY says the stored copy is in.
        const ASAVED = 0x0203F2B0, AKEEP = 0x0203F2D0, AGEN = 0x0203F310, AREADY = 0x0203F312, AN = 64;
        let aStored = null, aAt = 0, aLast = -1, aCloud = null, aCloudDone = false;
        try { const j = JSON.parse(localStorage.getItem("rotk-arrows") || "null"); if (j && j.data) { aStored = unb64(j.data); aAt = j.at || 0; } } catch (e) {}
        const aCount = (b) => { let n = 0; for (let i = 0; i < AN; i += 4) if ((b[i] & 15) === 7) n++; return n; };
        const aKeep = (b) => {
          aStored = b; aAt = Date.now();
          try { localStorage.setItem("rotk-arrows", JSON.stringify({ data: b64(b), at: aAt })); } catch (e) {}
          try { if (aCloud) aCloud.set({ data: b64(b), size: b.length, at: aAt }).catch(() => {}); } catch (e) {}
        };
        (async () => {
          try {
            const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
            const id = db && user ? await user.id() : null; if (!id) { aCloudDone = true; return; }
            aCloud = db.doc("data/users/" + id + "/save-rotk-modded-arrows");
            for (let t = 0; t < 30; t++) {
              try {
                const snap = await Promise.race([aCloud.get(), new Promise((_, r) => setTimeout(() => r(new Error("timeout")), 10000))]);
                const d = snap && snap.exists ? snap.data() : null;
                if (d && d.data) { const b = unb64(d.data); if (b.length === AN && (!aStored || (d.at || 0) > aAt)) { aStored = b; aAt = d.at || 0; } }
                aCloudDone = true; return;
              } catch (e) { await new Promise((r) => setTimeout(r, 3000)); }
            }
          } catch (e) {}
          aCloudDone = true;
        })();
        const aSync = (h) => {
          const gen = h[E(AGEN)] | h[E(AGEN) + 1] << 8, o = E(AKEEP);
          if (h[E(AREADY)] === 0 && h[E(XSTATE)] !== 1) {
            // Put the stored copy in (again after a reset): every save slot the game hasn't written yet. With nothing
            // stored, once the account copy has been looked for.
            if (aStored && aStored.length === AN) {
              for (let i = 0; i < AN; i += 8) { let z = true; for (let j = 0; j < 8; j++) if (h[o + i + j]) z = false; if (z) h.set(aStored.subarray(i, i + 8), o + i); }
              h[E(AREADY)] = 1; aLast = gen === 0 ? 0 : -1;
            } else if (aCloudDone) { h[E(AREADY)] = 1; aLast = gen; }
            return;
          }
          if (gen !== aLast) { aKeep(h.slice(o, o + AN)); aLast = gen; }
        };
        (async () => {
          try {
            const [db, user] = await Promise.all([window.claude?.use?.("db"), window.claude?.use?.("user")]);
            const id = db && user ? await user.id() : null; if (!id) { p2Done = true; return; }
            cloud = db.doc("data/users/" + id + "/save-rotk-modded-page2");
            for (let t = 0; t < 30; t++) {
              try {
                const snap = await Promise.race([cloud.get(), new Promise((_, r) => setTimeout(() => r(new Error("timeout")), 10000))]);
                const d = snap && snap.exists ? snap.data() : null;
                if (d && d.data) { const b = unb64(d.data); if (b.length === N && (!stored || used(b) > used(stored) || (used(b) === used(stored) && (d.at || 0) > storedAt))) { stored = b; storedAt = d.at || 0; } }
                p2Done = true; return;
              } catch (e) { await new Promise((r) => setTimeout(r, 3000)); }
            }
          } catch (e) {}
          p2Done = true;
        })();
        const readBuf = () => { const h = H(), o = E(PBUF); return h.slice(o, o + N); };
        const keep = (b) => {
          stored = b; storedAt = Date.now();
          try { localStorage.setItem("rotk-page2", JSON.stringify({ data: b64(b), at: storedAt })); } catch (e) {}
          try { if (cloud) cloud.set({ data: b64(b), size: b.length, at: storedAt }).catch(() => {}); } catch (e) {}
        };
        const btn = $("pageBtn");
        let undoSlots = [], snap = null, snapSt = -1;
        const readSnap = () => { const h = H(); return { page: h[E(PAGE)], lock: h[E(LOCK)], lockPg: h[E(SESSPG)], hdr: h.slice(I(HDRS), I(HDRS) + 4 * 0x70), heads: h.slice(E(SAVED), E(SAVED) + 32), arrows: h.slice(E(ASAVED), E(ASAVED) + 32) }; };
        const slotUsed = (hdr, k) => { for (let j = 0; j < 0x60; j++) if (hdr[k * 0x70 + j] && hdr[k * 0x70 + j] !== 0xff) return true; return false; };
        setInterval(() => {
          if (iwram < 0 || linked()) { btn.hidden = true; undoSlots = []; snap = null; return; }
          const ew = ewOf(); if (ew < 0) return;
          const h = H();
          // Page 2 into the game's memory (again after a reset clears it), and every change of it kept.
          const xs = h[E(XSTATE)];
          if (xs === 1) {}  // the save file has them
          else if (h[E(PREADY)] === 0 && stored && stored.length === N) { h.set(stored, E(PBUF)); h[E(PREADY)] = 1; lastGen = h[E(PGEN)] | h[E(PGEN) + 1] << 8; }
          else if (h[E(PREADY)] === 1 && stored && used(stored) > 0 && used(readBuf()) === 0 && (h[E(PGEN)] | h[E(PGEN) + 1] << 8) <= 1) { h.set(stored, E(PBUF)); lastGen = 1; }
          if (xs === 2 && p2Done && aCloudDone && h[E(AREADY)] === 1 && (h[E(PREADY)] === 1 || !stored) && !h[E(XREQ)]) {
            h[E(XREQ)] = 1; try { window.__slog && window.__slog("save file: page 2 and arrows copied in"); } catch (e) {}
          }
          const gen = h[E(PGEN)] | h[E(PGEN) + 1] << 8;
          if (h[E(PREADY)] === 1 && gen !== lastGen) { if (lastGen >= 0 || !stored) keep(readBuf()); lastGen = gen; }
          try { aSync(h); } catch (e) {}
          const st = gameState();
          btn.hidden = st !== 9;
          if (st === 9) { const t = "Page " + (h[E(PAGE)] + 1) + " of 2"; if (btn.textContent !== t) btn.textContent = t; }
          // Undo for a saved-over hero: the save screen's 4 headers are watched from the moment it opens.
          if (st !== 9 && st !== 16) { undoSlots = []; snap = null; snapSt = st; return; }
          if (st === 9) {
            const cur = readSnap();
            if (snap && snapSt === 9 && cur.page === snap.page) {
              for (let k = 0; k < 4; k++) {
                const a = snap.hdr.subarray(k * 0x70, k * 0x70 + 0x70), b = cur.hdr.subarray(k * 0x70, k * 0x70 + 0x70);
                if (a.some((x, i) => x !== b[i]) && slotUsed(snap.hdr, k) && !undoSlots.some((u) => u.page === snap.page && u.slot === k))
                  undoSlots.push({ page: snap.page, slot: k, hdr: a.slice(), heads: snap.heads.slice(k * 8, k * 8 + 8), arrows: snap.arrows.slice(k * 8, k * 8 + 8), lock: snap.lock, lockPg: snap.lockPg });
              }
            }
            snap = cur;
          }
          snapSt = st;
          if (undoSlots.length) $("qsBtn").classList.add("can");
        }, 100);
        const press = () => { try { H()[E(FLIPREQ)] = 1; } catch (e) {} btn.classList.add("on"); setTimeout(() => btn.classList.remove("on"), 140); };
        btn.addEventListener("pointerdown", (e) => { e.preventDefault(); press(); });
        window.__slotUndo = {
          can: () => undoSlots.length > 0 && (gameState() === 9 || gameState() === 16),
          undo: () => {
            const u = undoSlots.pop(); if (!u) return false;
            const h = H();
            h.set(u.hdr, E(UBUF)); h.set(u.heads, E(UBUF) + 0x70); h.set(u.arrows, E(UBUF) + 0x78);
            h[E(UPAGE)] = u.page; h[E(USLOT)] = u.slot; h[E(ULOCK)] = u.lock; h[E(ULOCKPG)] = u.lockPg; h[E(UREQ)] = 1;
            snap = null;
            const n = $("saveNote"); if (n) { n.textContent = "Saved game put back."; n.hidden = false; setTimeout(() => { n.hidden = true; }, 2200); }
            return true;
          },
        };
      })();
      // Backpack page 2 (Jordan, 2026-11-11): the Orc Head and arrow slots have their own Backpack page (tools/orcslots).
      // Down from the grid's bottom row turns to it and up from the Orc Head row turns back; this button does the same in one tap
      // (PGREQ 0x0203F600 + a Down press, turned by the game code's cursor move). 1-player only: 2-player games keep the old slots.
      (() => {
        const btn = $("bpBtn"), PGREQ = 0x0203F600;
        const ewOf = () => { try { if (window.__mp && window.__mp.ewram) return window.__mp.ewram(); if (window.__mp && window.__mp.wide && window.__mp.M._rotk_ewram) return window.__mp.M._rotk_ewram(); } catch (e) {} return iwram >= 0x40000 ? iwram - 0x40000 : -1; };
        const twoP = () => { try { const mp = window.__mp; return !!(mp && (!mp.wide || mp.online || (mp.M && mp.M._rotk_link_on && mp.M._rotk_link_on()))); } catch (e) { return true; } };
        const H = () => emu.Module.HEAPU8;
        setInterval(() => {
          try {
            if (iwram < 0 || twoP() || gameState() !== 10 || window.__hdBpOn) { btn.hidden = true; return; }
            const h = H(), ew = ewOf(); if (ew < 0) { btn.hidden = true; return; }
            const ui = (h[iwram + 0x1FE0] | h[iwram + 0x1FE1] << 8 | h[iwram + 0x1FE2] << 16 | h[iwram + 0x1FE3] << 24) >>> 0;
            const cur = ui >>> 24 === 2 ? h[ew + (ui & 0x3ffff) + 0x62] : ui >>> 24 === 3 ? h[iwram + (ui & 0x7fff) + 0x62] : 255;
            const sub = h[iwram + 0x41C0], p2 = cur >= 20 && cur <= 25;
            btn.hidden = sub !== 0 || cur === 255;
            const tx = p2 ? "\u25C2 Backpack" : "Orc Heads \u25B8";
            if (btn.textContent !== tx) btn.textContent = tx;
          } catch (e) { btn.hidden = true; }
        }, 150);
        btn.addEventListener("pointerdown", (e) => {
          e.preventDefault();
          // PGREQ plus a short Down press: the game code makes the turn in its own cursor move (a turn made outside it
          // left the cursor showing the picture of the item it had been on)
          try { const ew = ewOf(); if (ew >= 0) { H()[ew + (PGREQ & 0x3ffff)] = 1; emu.gameManager.simulateInput(0, 5, 1); setTimeout(() => { try { emu.gameManager.simulateInput(0, 5, 0); } catch (e) {} }, 90); } } catch (e) {}
          btn.classList.add("on"); setTimeout(() => btn.classList.remove("on"), 140);
        });
      })();
      // Legolas's arrow slots (Jordan, 2026-11-08): two arrow-only slots under the Orc Head slots (tools/orcslots). In play
      // his L button puts on the next quiver (worn -> slots -> worn) through ACYC 0x0203F313, and shows the worn arrows
      // (or a faded quiver when none are worn). In 2-player games (v124) it flicks the game's own L instead (a short release or
      // press, which the game code turns into the next quiver on both GBAs: tools/orcslots), so both players' games stay the same.
      (() => {
        const PICS = {"0": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACK0lEQVR4nKWVIXDbMBSGP+8GAjM2sQkGZixiCiwsTJlVlCvLigLbwLI2yDFzUK+wMGYKy2CgoMpaGKaB1DknZ8fe9ojuLOl9+t/7LUX8R4y64yDkN7x7pxiXH/Ooau2Xqo/PyV1oA3IiBZnhRHqA/VVcDr6H5+QuPI77tcA4joPWOmitw6DXCUAxVkalTIDJ5Y8wuDC8bV64mf8+Wqe1DkoppJQAZFnG7m3Nerurzfe1bsL5HfZhxpXuVc5ba7HWslqtcM4BivVsVpeuXlERg14nXOneQVWhpgxUSjHbQ2rzVZqhHOvtLsryLUW/ipJJKbm/v0cphbW28dC1pTuFwTY8jvuh89kXgMVi0WY70EJRGZblW3abJwCMMTjn8N6T53nj/laKYG9nIQTZywNXPFHWorVuhLVWJIRASomZPFJWtnccJEly9idvdB3snSZLvVFKsXi44dONAEynU6SUXF9ft7+CTkNKiVKKwtbWWoaXEz7dCIB7ej+boxGktQ5CiCM1AN571tvdAbb8mLP6tfl3ULlkRZTAkfTxASbkN0bdcWWvWpXOe4+19sjSaZoCsPyYR6ozwS4HyMErfSUrYWfNEMfx4boxxmCMAfZOy/O8vDdM+tOj92jUHYfy23RWUZqmOOdwzmGMQSlVQNBah+IwIQQ2XXuk5vQBbCpd5L3He49zjizLDj2TUpIkSRBCMBwOyfM8un29jS5GP6sTNYAAgtb66MNJ2VrFH3QyFCe5LifQAAAAAElFTkSuQmCC", "1": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACKklEQVR4nKVVoZabQBS99FS0DhncgEPCKlJFZLYqdV1Hqji4bV1XEdddl65KcLGrsutIVDeqicQNOKL28AevIjBLshNCTq95hzkzc+e+d99DwX/A7DukOxbS1QZVTJ5WimzvO9ki1cA5pziOSbbP6Zi47n6B0zEF2VmoEx3bEzKVfIB8gDzPI7zG9qhUcM6JiN4o8gGauIzmnkNzz6mTnYfq4jiOpaoqJT5AL+MBTVxGE5c1Er2XLSZJIuJsNgMRkaIoSkViu0zs/Rk8wHYZvi2zxsdLiYIgUOoRAHHOyTAMxXYZOroGAOjau7jekUjd1kh0iCiKFJQeeRx2xfrzOm9z/Hx4nkdERHPPEbUJmUoAThpB2kcyhEylbrrAcDjE5fR5T43f4nxrIk1X0dE1DJAIMgDIswIAMPecRlWNBazgA6QxVXxbPRMPMDGdTlGaEZPSJJ+jM0bQITSmwuqZsHomAGCzSFClsWqzu49a4x0nXecDpOn7ajaLBHlaIFpGAADOOQzDwI++c/Sek4rqKRNrr8TKaptgNBqBcw7dsWD25bVqlbo8LXbpsjVs0xx5WuCmNEHytFK2+gdcBlcYX32HNRhIyRrNEDKVqrp0bQ2/bxc74qzA/f5Z6oc+0tUGj+MZgtlt479JBjEwQ6aKSY1yoFaPeRkPyAfo6+QXHUvdScay80W/aEzFTVYgLJ24TXOsl5lQeP33D91dfHpzbxtpdNj59y37r45/NEUzKZl6Sx0AAAAASUVORK5CYII=", "2": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACTklEQVR4nK2VIXDbMBSGP+8GUrYyGxpmTGUWq8cMDRfWsCwsYV1RW9SY9YKyormshmZr0GIWw7AIyqyBZhpInWWN4+a6PqI7naRP///ekyz+IwatU2N/KihWNtUYlVOrbu2Husnz3qU5712a10AzUVJ0gvX4DNsXH+smF0XOw8MDgLkeX9Te8CzsmUIVLB4VtCAqp3iuB3tYtYcADAYDMxqN+P7tivJoRRRFm7WBCI3wBK7rAJDcpzy1NFmW7T2v1joApRRSSoB/IFXkWU5yn+JLH+EJfBHsOwrYYx2A1psbGmOMsSzL2lZTRb8/RHiC6/HF20CVDVmWWVLKDWzbMl/6/HhWR0MaoMG6l1ApJcvfS1NBAB5nj4dsPxxUwTrDDr70gbUapTS60KR58n6gs7BnfBFQwbbVBCJ8P5BjO7iuQzfs0hl2KI9KAAq1bpzJzaSxwQ8CBSI0utDMsjmzbE437BLHMc7nY9I8Ic0TlNKNsINAtmsjvROkdwLALJvji4A4jrm9vQWgvGsujFdBgQiNY/+ttAqmC02WZRtYVE5ZXMRvB9muvTO3BbZk3iKOY36214/qoHVaa99B1lX52S7pu2QMQFROrVCtyFUb5/gJ4S5qYY3dfBb2TGWVL32uohGwrrQ0T7b3mhu7TbGyCdpT5rq98zc1KrpLxiilUUpzFY2Q3kkFIRChqS6z/L1k6rQR7oJ0ccqJs9j5APe+dZViXWhTqUhUus5Zvs7d5OvEKKXp94ekeWKlwC9RmC/5rlON1lW2vOz8F7YdFH8AAJspxgOYp3UAAAAASUVORK5CYII=", "3": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACUklEQVR4nKWVLXjaUBSGX/ZMIBOXuN04NpU6rqQucjjqyhS2z9SKSqZaZKc6VINjEhfqwIHacIlMHJG4M9GG0RIg247Jk/tz3vudn3tr/If5Vl2UbZGkGcW3n21qZWvflA2KiFQBJV4H+/Y7idfZwg5ZKeju7g4RkTiODwL9jiX17AfjQRuAfrZh6rYOgkplAkRRJK1WiyRJcBznxbqeZ8hZw0ZZBgDjxxUb6yPD4fCgv1JFAOfn57Vut4tSqnR+sUoZP65QtslZw0ab84NqAN4em3w+ocRxLIWqQk1ht6MZZw2bT4PVv4PKYLshU7a5VceRNFQC7cJERKa3ejuepOsq2//eLi8vRUQkumlK/ODJ/VVD/I4lwMl2OFgMr83vWKLNOd1uF9UOX6jpecbJ/ZVBtm2iLIOLxoogCFDtEIA03wAQ3TSPqjqawMJ6niG2Ud/+a1cRrhpcX1/jOA4A91cNlGVw/nle/QraU2PU0a5Cu089NVsmaHNOEAREUQRAGiZHfZysup5niP1cxoWa2TIhTdcMR0MA4jjGcRz8wfKgn5OKdkO2HfsDrqnJiCAIiOMYZVv4Vr00V5VCl6ZrZssEZZskWU6arumPMgD62abWWk4J9Xv0eIrWzVLY0WLwO5YUeVG2SThZPIHzDd8m+e5eeXDfkaQZF7NfzNqtvbfpqKL+KCPJcpIsJ5ws0K4qIPQ8Q4rDxA8eMztH6yahfo/rtfcewJPl/dz5236xjTr9UYbfsdCuIslyFqt0q/Dnlyv58HWw57dKH8nrzn8Vtkr2G6b4EIcswBqAAAAAAElFTkSuQmCC", "4": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACcklEQVR4nKWVL5DaQBjFf+lUIINLXPdcropzRB4uFgdVxDF1tKqDgqo7XK/qQF1wVOJydTkHqsVt6hJ3kbivggvlT8gx02cy2Wy+t+99b3cN/gMDqyLKtoiTlPzZT9dG0dw3RYMiIucQxV4L+3ZM7LW2ZKdQSHR3d4eIiNb6JOGgZUkl/cFs1ASgn655rF2fs759hGEoOcIw3CPseqaEYSjhTV201tL1TOl0OqUuFCoCWK1W+L4PQKPROPJ9Nmoy+7mC6CNXjo1bfSpd+NtTHxaLBZPJxABEay0XFxdGrubKsbfzbqcRzd6MRqNRSnQWOp3Otl/3PWdj501d9IMn9z1Hup75angKFYmIGIaxtStXJiISxzG+79N2IE6ez17skfeHJLvQWotSisdbF2VXeVzGJMkz/WlaWGsXR2E4RSIiMhwO8X2f60/RnpquZ5bLKSI6hY1dK9rOaksGkGRrAMKbemmfSuXm6Hqm2GZl++7WFMHKYTwekxtw33NQlknj89P5R9AhbLOCbVex7SoA0TLGrT7h+z75aZUEcWmNk/toT80LgbJMlGUSvYRgMp0AICIYhsFgtDxZ51VFtllBed9Qlvlv7IUYMNR8CoDWGmVbDKxKYa/Osi4at4mWMaoZEKfZbqTpp2sjuFIE7iXu7BHXrReSlYZh0LLErSkAlF0lmC+ATdK+z7Pdf+Wh9o44SWlHv4ma10d3U6mi/jQlTjPiNCOYL3BriiRbc+kNyY+dQcsS/eAR2RmuWydwL/mw/GMcXoCvxnvQsiRXAZue9acpg5aFW1PEacZilWwV/vrSk/dfR0d1z9lHcrjzD2w7C38BO4I4ssHVw/MAAAAASUVORK5CYII=", "5": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACNUlEQVR4nKWUL1DjQBSHv9ycQIJLTm3OpW5xPQfnMqeoK6c2pxgs6jgVXOccc4qi0ipAMXGtu8MR1cbRqqYOJO6daJOBktIUfjMrNn/e731v3z54h0REBpOBiIiE0U8REVn27YdlAS7+Xiz9KVcQNLjqdwmCBgDDbLhepnl2g8lgqVnLt8UoZsvsyTy/9Yg8V3P575KaUyulMwqJ6w77gWYUaOhfYcwelmVZ6yHNqYxCeqF+kWVBopDJtS87oZbIqJWlLtW8HCyaGYVERhUr3wNvM1okyM02m8hOqOXsLipIjFpt8rGK0fkYi3Yik2tf0iSj007o8Jtd16dNjMv4nSgLys+kF2qZXPtiFLLZpFLZKndJy7fFsTfo98ecnPqkSUY2uqffHwNz6ldU2t5lcuwNHHeL/UBzfBjjaefZ+7LufKpKREYhXs0u9tt1h0474eTU59O3GIDIKBx3i6+/ktKYlYi8ms123WG7PqO4vcnY3VUcH8b0Qg3A4eP41RgrjYxCHHvjGQ1ANn3kfAyddkIv1Dx0oZEmbzd6WrJcT4ytqy/QGbn0Qo32NPMuXN8oz/72JsPTDtnonmz6yFE8BeChizVyRzTShGOguXdQavZqM7R8W/JSedqh8+cWgHQ4XWxn2Qk1SZpw6WlOgCRNeOhWvz7FTGv5tvRCnY+bYuy0fLu4vAcXB7LZRM7uovWI8kA5BczO7Cie0vJnnZhf2pzw7C6SH5+/v4hbBU2Mev5g1RQo0395QDCT8eoiIgAAAABJRU5ErkJggg==", "6": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACLElEQVR4nK2VIXPiQBTHf7k5QVGt27itzJ1KXWzOLRbVQeUrdKrSUz0U/lxRC5/gZh1YHFEtEtQljlOAexU0lJYmpTd9ZifzNv9f/m/fy8I7YSMlNWkxxoiIiDFGgLq99ZBRGkgVzBgj1todREQ+DrKRknsbyWqF3NvoQKBnlCQaSTQ70NP6ZnhViVEaSJTOODkR1muPZvN5b6KRONb452cADO4yAPqLar0vVQkVnDLpBqzXHpNucJAfjxcM7jKC0CeONXGsq6TqHQHc20iK2T9UcMr3zsTbd7MPjGNNp7+o1ftaByrFjTGyWiHNJt5+yYLQ38He++jK0u2Hc85rtw0iIiUEYJblx7x+PKiEtVotoqvtwQehTz5fkhcbtlX7JFDPKLlUD7Tbhvhm+sJNoj8R5KsG/vkZV1FOq9UivpkCMHsoABjdhrXDehQo0UhebJhOcqaTfAcj/kV/Af0F5PNlLewoUPBNcRH5XETbLptOci7VA8PhEGstQNne/+8o0YivGrvnEpYXG5xzL2A/fmaVOrVzBFs3r8NXDfJiA+A55wQgTVOyLOPp+WCmjipdeT77LX3tijLtAXS7XcIwJE1TeOO6qJ3mnlFSlioIfQa/nzvt1Q9UjDE457DWMhwOcc69q78fYhMtNtHSM0pGt6EkGgHKlZ5R8vePkUQjaZoKINbajzkqhUoXsD2za1fQM9tOzOdLxuPFzqG1VjqdzoHuMdbk9eTX3TtV8Qib1BjWForhvQAAAABJRU5ErkJggg==", "7": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACN0lEQVR4nK2VIXDbQBBFnzoFLlOgi3RhapCgzXRlmqKUOUUKbFhalBhpijKFhTayjdoij1kcZrMKOWI+I7sshmZboEhVEil22vwZzUk3p323e7u3Fv+hRqsmyvMwcUw2Tgcbq2zti7JJudVw+F0uLs6kCuTWAlruKW4tyGFP0nw+ExGR+XxWCYl8W0KH9AkPBfKxVC/LJq+vEwCUeoOIiGVZd8IROohSNk2tANDnP4D3dLs/S8MGFaFLkpj9/QPLmOuq/xiPF/Q7Ma5Xp3+s0PyqXAtQuYPi7o+OPd62Yyv71tq5A9Ta4UN38ai90tAV1V1g0YllOQzk9buRpbVDXe0B4Hr1HLZt01tBOexkJMthIEm8yueL79tUekZVsPOTUe6F69VZmRuMWZNG7ZlAkW+L1g4ZrOhN6DwjSCmbutrj6Nij6JkxawAuI6+yhmCHrIO/dZOpqRX9TsxtNgLQC9MkybLzvnbyKCvOrEAnY4PWDv1OzGWUXjvfNr8ftbEVVOYNkCdBBpsONpwnyb+DipCSOStp1uh3YsLeIcrzaLRqpWe1U+iMWTMZmzsp3b5aAzAdbKzNxwbJaET/0wQ3CEphjxZs5NuShcr16nS+TnIwhUQafJ7SumjQPHpFcHbKZrUCYqnqTWWSXuhIL3Qk8m25jDwJHdKWkI5Evi3LYZC2i96hNFo1iWYPe9hWYuTbUvACpWzaV2siP83ElblhPF6k1xQQzc6kffDlgd1dXJP7lZ8ZfYr+AP1mDtipSnxVAAAAAElFTkSuQmCC", "8": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACaElEQVR4nJ2VrXfiQBTF7+xZsX8CXdWpy7pkVVKVkZFDFVQFZBx126pQVxzrICqgaNQeZFClqlR1cRkUG9fKurcCwmlLdoC9Zk4yM+839735YNCIiGg6neH09Dsr6z82emQZFczmOYp2MW+Wjv2kAzHGmONYuLt7oLJ+y5ii1TqCZUw3sH9JC9LJ91v0+vyC68trAMBi3gSQHBaEiKhos2xJvW78zpHnSgrDLmXZkoiIPFeSlH6p60Kljvo/B8iyJSn1BwAwTtOtMfdpiqARAABsIWCalnbxpYUr1OvGNE5TJEm0Geu5kmwh3gFtIXB1FWjjfdaBmsE5AwApfbq5adPJyVdmCwHOV0V3TGcD27VoLahQkkQMq5LRYHC7+T99nO4z/XBJ6RMRURyPKHtaUhh2yfdbBEC7EYADtrfvt8g0LVSrDdTr1XduPFfunL83iHMOziuQ0tvAACBXCgAQxyOtK20BC3mupArnm28hbCTJGLe3fTC2ChGGXXBewfn52eFXUKEK5xDChhA2ACBN71GkcX220R9+0cbYCfJcSfyDGwBQSiFJIlSrDWTZEot5E5fXL/8PepuyQm/AbDZ3cHFxiR/hAyyjgmOjV1qrvVKnlEKa3sMxHSiVQymFKOoAwPpZkBgMH2GYR6jXzFKYdjP4fouKVDmmg3ZnFTxXCuNJ8nYuSfkLs3mOm1BgOPy99TZpHUVRZ+0gR7vTgRB2AYHnSioWkz0t8focoV4zcXGVolb7tvUA7rqCmFKKChfDvlrVbLKqXdwYkVI5giDAeJKw8STBaJTR2dnJVqb2OUf08eR/SNte+gvDeCn5qW5r2wAAAABJRU5ErkJggg==", "9": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABoAAAAUCAYAAACTQC2+AAACSklEQVR4nKWVL3TTUBTGf+EgOFOZW6cSGVyHqmxwD1SHaqdeqzZcsFOx1K0oUhVQ7VRPHcUxFapYZKqCpKpn7iK2l401XdPDZ+7J+3O/fO/+g//AacORXyNbjF2tkE1nn5UtioisVkiSxBsvAtx4R9y4F5wFSwZ9m2HvYLc/Xa0QEZE4DjcShcoR5dmiPFu0bglgbHXEcShJEouISJLEa8qUZ8soaEoSa0li/ZBsd8RxKFq3RETWHBglyrMlzycyCpoyCppPEj3ftDGbzRkOLy04ljyfyOHhW8uQaFUvzvVen6BVnXf978BtfAEsy7IqEd2SFLYg06qOW3cBqPktoM9wOgewygi2EpWQiojIzy/dYv337LLK9d1hYpbEuohNqByBzfVjUFpHZQiVI2r/D93uMUed6B81yrO33q9M5Hkubt0lisYFGcBVtgQgibXAfTI8RmngHkN5tjRc+/677TOYLYmiMSb2o6CJW3d5dTIs9VlJUcO1UW0f1fYBmH6dYZ7RCJj9yHhKUSU1o6BZJEESawmVUySB1i3J84kYbPKzVZF5MpPWR50Iz3PNthVFY2q1N1yP9xl0apw2nFKySnWUphlpmtH9fMH4g0+aZpxPF8X+oFPjOrM5C5Y0uYG+I5+uFtU6A9yl9F1can6LqPceKDLtYSeQi/YBg77Nx28LXl6+4JR1sqdQNMxQOUWnBowlVI7k+USUZxdDsGwAbmW8C3pRLw3X5ny6IFQOqu2TzTOG0znTdGnB7Szb21v3W0WaPK5843QX/AW/yVik/G0kAgAAAABJRU5ErkJggg==", "q": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABgAAAAQCAYAAAAMJL+VAAAAiklEQVR4nGNgwAIEHK/+x0dTBXAIFP/HRg8dgB4cHIZUCB6YobiCAx5c5FhGyHB0eZIsgWu2XAKhg46i0HB5mDhMHSmW4DIcp2VQ9cQZbniVKMMxLBl8PiDSEvLiQLOZOEtg8lD1xBkOS3roluCiYT4mpfhAT9/oLoXRhPILSZbgKk2pUvBRqzQFAAlpqTJ6zUZpAAAAAElFTkSuQmCC"};
        const ACYC = 0x0203F313, ASLOT = 0x0203F2A0;
        const ewOf = () => { try { if (window.__mp && window.__mp.ewram) return window.__mp.ewram(); if (window.__mp && window.__mp.wide && window.__mp.M._rotk_ewram) return window.__mp.M._rotk_ewram(); } catch (e) {} return iwram >= 0x40000 ? iwram - 0x40000 : -1; };
        const H = () => emu.Module.HEAPU8;
        const r32 = (o) => (H()[o] | H()[o + 1] << 8 | H()[o + 2] << 16 | H()[o + 3] << 24) >>> 0;
        const hero = () => iwram + 0x3C00 + 0x1AC * (H()[iwram + 0x3F59] & 1);
        const isArrow = (w) => (w & 15) === 7;
        window.__arrowMode = () => {
          try { return iwram >= 0 && !inMenu() && H()[hero() + 0x19F] === 1 && ewOf() >= 0; } catch (e) { return false; }
        };
        const twoP = () => { try { return linked() || !!(H()[iwram + 0x4144] & 0x20); } catch (e) { return true; } };
        let lastCyc = 0;
        const cycle = () => {
          if (twoP()) {   // 2-player: flick L (the game's own button, so both GBAs see it)
            if (!window.__lBlip) return false;
            lastCyc = performance.now(); window.__lBlip(); return true;
          }
          const ew = ewOf(); if (ew < 0) return false; H()[ew + (ACYC & 0x3ffff)] = 1; lastCyc = performance.now(); return true;
        };
        window.__arrowL = () => window.__arrowMode() && cycle();
        // The arrows on the hero and in the 2 slots (local player).
        window.__arrowInfo = () => {
          try {
            const ew = ewOf(), pl = H()[iwram + 0x3F59] & 1, worn = r32(hero() + 0x44);
            const slots = [0, 1].map((k) => r32(ew + (ASLOT & 0x3ffff) + 8 * pl + 4 * k));
            return { worn, slots };
          } catch (e) { return null; }
        };
        const lBtn = document.querySelector("#pad .b-l"), aq = lBtn && lBtn.querySelector(".aq");
        let shown = "";
        setInterval(() => {
          if (!lBtn) return;
          const on = window.__arrowMode();
          lBtn.classList.toggle("arrows", on);
          if (!on) return;
          const a = window.__arrowInfo(); if (!a) return;
          const t = isArrow(a.worn) ? (a.worn >>> 8) & 255 : -1, key = t >= 0 && t < 10 ? String(t) : "q";
          if (key !== shown) { shown = key; aq.style.backgroundImage = "url(" + PICS[key] + ")"; aq.classList.toggle("none", key === "q"); }
          // Auto plays Legolas too: with no arrows left on him it puts on the next quiver from the slots.
          if (window.__auto && window.__auto.on && performance.now() - lastCyc > 1500) {
            const empty = !isArrow(a.worn) || ((a.worn >>> 16) & 255) === 0;
            if (empty && a.slots.some((w) => isArrow(w) && ((w >>> 16) & 255) > 0)) cycle();
          }
        }, 150);
      })();
      window.addEventListener("keydown", (e) => { if ((e.key === "c" || e.key === "C") && !e.repeat) { e.preventDefault(); if (inMenu()) undo(); else grab(1); } });
      window.addEventListener("keyup", (e) => { if (e.key === "c" || e.key === "C") grab(0); });
      // In play the Undo button is Grab (Jordan, 2026-11-08): the game's action (pick up, open a chest or the Shrine, talk),
      // which R and B no longer do. It reads Open next to an unopened chest or the Shrine, Full when the backpack is full,
      // else Grab. Items a little beyond the feet are walked to first (window.__stepPick).
      const qsLbl = $("qsBtn");
      let grabbing = false;
      const grab = (on) => {
        const gi = (k, v) => { try { emu.gameManager.simulateInput(0, k, v); } catch (e) {} };
        if (on) {
          if (grabbing || stepping) return;
          qsLbl.classList.add("on"); setTimeout(() => qsLbl.classList.remove("on"), 160);
          if (window.__stepPick && window.__stepPick()) return;
          if (window.__xbPick && window.__xbPick()) return;
          grabbing = true; noL.add("grab"); sendL(); setTimeout(() => gi(11, 1), 40);
        } else if (grabbing) {
          setTimeout(() => { gi(11, 0); setTimeout(() => { grabbing = false; noL.delete("grab"); sendL(); }, 50); }, 120);
        }
      };
      window.__grab = grab;
      const qsDown = (e) => { e.preventDefault(); if (inMenu()) { undo(); return; } grab(1); };
      qsLbl.addEventListener("pointerdown", qsDown);
      window.addEventListener("pointerup", () => grab(0), true); window.addEventListener("pointercancel", () => grab(0), true);
      setInterval(() => {
        let t = "Undo";
        if (!inMenu() && iwram >= 0) { const g = window.__grabInfo ? window.__grabInfo() : null; t = g && g.open ? "Open" : g && g.full ? "Full" : "Grab"; }
        if (qsLbl.textContent !== t) qsLbl.textContent = t;
        qsLbl.classList.toggle("full", t === "Full");
      }, 120);
      document.querySelectorAll("#pad .btn[data-in]").forEach((el) => {
        const id = +el.dataset.in;
        // L and R are never swapped (Jordan undid the in-play swap, 2026-11-06).
        const press = (on) => {
          if (id === 8 && on && !(window.__mp && !window.__mp.wide) && gameState() === 5 && iwram >= 0 && emu.Module.HEAPU8[iwram + 0x41B8] === 2 && window.__onlineMenu && window.__onlineMenu()) return;
          el.classList.toggle("on", !!on);
          if (id === 10) {
            if (on && window.__arrowL && window.__arrowL()) { el.__arrowHeld = true; return; }
            if (!on && el.__arrowHeld) { el.__arrowHeld = false; return; }
            // The skill on the game's B slot is cast with L (Jordan, 2026-11-08): L, then B for a moment (the game's own
            // L + B Quick Skill), so the game checks Spirit and plays it. Without a skill there, L is just L.
            lTouch = !!on; sendL();
            const sk = skIcons[1];
            if (on && !lCast && sk && sk.classList.contains("show") && !inMenu()) {
              lCast = true; sendL(); skillPressed(el, sk.__v);
              setTimeout(() => { try { emu.gameManager.simulateInput(0, 0, 1); } catch (e) {} }, 60);
              setTimeout(() => { try { emu.gameManager.simulateInput(0, 0, 0); } catch (e) {} }, 200);
              setTimeout(() => { lCast = false; sendL(); }, 240);
            }
            return;
          }
          // B only hits (Jordan, 2026-11-08; Grab picks up and opens). B never casts (its skill is on L), so L is let go
          // while B is down.
          let sid = id;
          // R only flips menu tabs and casts its skill (Jordan, 2026-11-08): in play R alone (no L held) does nothing.
          if (id === 11) {
            if (on) el.__rBlock = !inMenu() && !(qsHeld || lTouch || lCast);
            if (el.__rBlock) { if (!on) el.__rBlock = false; return; }
          }
          if (id === 0) {
            // L is let go first and B goes down 40 ms later (only if the finger is still on it); after B comes up, L comes back
            // 50 ms later unless B went down again. Pending timers are cancelled, so fast tapping never leaves L + B together.
            // v223: a let-go no longer cancels a B that is still waiting its 40 ms (Quick Skill Select keeps L down in play,
            // so every tap waited): a tap shorter than 40 ms used to be dropped. L comes back only once the game has seen
            // B let go (buttons can be held a tick longer now), so L + B never meet.
            clearTimeout(bFreeT); if (on) { clearTimeout(bPressT); bPressT = 0; }
            const bFreeAfter = () => { bFreeT = setTimeout(function w() { if (bDown) return; if (window.__hitStepLock || bPressT || (window.__keyBusy && window.__keyBusy(2))) { bFreeT = setTimeout(w, 15); return; } noL.delete("b"); sendL(); }, 50); };
            if (on) {
              bDown = true;
              const lWasOn = (qsHeld || lTouch || lCast) && !noL.size;
              noL.add("b"); sendL();
              if (window.__stepHit && window.__stepHit(() => bDown)) return;   // v223: a few steps to the nearest foe, then the swing
              if (lWasOn) bPressT = setTimeout(() => { bPressT = 0; try { emu.gameManager.simulateInput(0, 0, 1); if (!bDown) { emu.gameManager.simulateInput(0, 0, 0); bFreeAfter(); } } catch (e) {} }, 40);
              else try { emu.gameManager.simulateInput(0, 0, 1); } catch (e) {}
            } else {
              bDown = false;
              if (window.__hitStepLock || bPressT) { bFreeAfter(); return; }   // v223: the step (or the waiting press) swings and lets go itself
              try { emu.gameManager.simulateInput(0, 0, 0); } catch (e) {}
              bFreeAfter();
            }
            return;
          }
          try { emu.gameManager.simulateInput(0, sid, on); } catch (e) {}
        };
        el.__press = press;
        // Only the finger that pressed a button can let it go, so a stick drag passing over it never touches it.
        let bp = null;
        el.__release = () => { bp = null; press(0); };
        el.addEventListener("pointerdown", (e) => { e.preventDefault(); e.stopPropagation(); if (pid !== null && e.pointerId === pid) return; bp = e.pointerId; try { el.setPointerCapture(e.pointerId); } catch (x) {} press(1); });
        const rel = (e) => { if (bp !== null && e.pointerId === bp) el.__release(); };
        el.addEventListener("lostpointercapture", rel);
        window.addEventListener("pointerup", rel, true); window.addEventListener("pointercancel", rel, true);
      });
      // Lift the black cover once the game is past the white power-on screen (about 70 frames).
      const lift = setInterval(() => { const f = frames(); if (f > 75) { $("bootCover").classList.add("gone"); clearInterval(lift); } }, 100);
      setTimeout(() => { $("bootCover").classList.add("gone"); clearInterval(lift); }, 8000);
      // Watchdog: if no frames run, ask for a tap; only restart if a tap does not get it going.
      const frames = () => { try { return emu.gameManager.getFrameNum(); } catch (e) { return -1; } };
      let last = -1, still = 0;
      const wd = setInterval(() => {
        const f = frames();
        if (f >= 0 && f === last && !window.__mp) { still++; stalled = still >= 3; } else { still = 0; stalled = false; }
        last = f;
      }, 1000);
      setTimeout(() => clearInterval(wd), 60000);
      $("tapStart").addEventListener("click", () => {
        const before = frames();
        setTimeout(() => { if (!window.__mp && frames() === before && before >= 0) { try { sessionStorage.setItem("rotk-autoplay", "1"); } catch (e) {} location.reload(); } }, 2500);
      });
    };
    window.EJS_DEBUG_XX = true; // load the unminified emulator files shipped with this page
    window.EJS_color = "#f08a3c";
    window.EJS_backgroundColor = "#000000";
    // HD graphics: a scene pass on the game's own pixels (richer water, local contrast, vibrance), then SABR smoothing.
    // Picture: Sharp HD, always (Jordan, 2026-11-06). Our scene pass (water, local contrast, vibrance), then
    // ScaleFX from github.com/libretro/glsl-shaders.
    const gfx = "rotk-scalefx";
    const withScene = (preset) => ({ shader: preset.shader, resources: [{ name: "rotk-enhance.glsl", type: "text", value: ROTK_ENHANCE_GLSL }].concat(preset.resources) });
    window.EJS_shaders = {
      "rotk-scalefx": withScene(SCALEFX_PRESET),
    };
    window.EJS_defaultOptions = { shader: gfx, webgl2Enabled: "enabled", mgba_interframe_blending: "OFF" };
    // Left thumb: a joystick that drives the d-pad. Right thumb: A and B.
    window.EJS_VirtualGamepadSettings = [
      { type: "button", text: "B", id: "b", location: "right", left: 10, top: 70, bold: true, input_value: 0 },
      { type: "button", text: "A", id: "a", location: "right", left: 81, top: 40, bold: true, input_value: 8 },
      { type: "button", text: "Start", id: "start", location: "center", left: 60, fontSize: 15, block: true, input_value: 3 },
      { type: "button", text: "Select", id: "select", location: "center", left: -5, fontSize: 15, block: true, input_value: 2 },
      { type: "button", text: "L", id: "l", location: "left", left: 3, top: -90, bold: true, block: true, input_value: 10 },
      { type: "button", text: "R", id: "r", location: "right", right: 3, top: -90, bold: true, block: true, input_value: 11 }
    ];
    window.__romFull = game;
    // Online games run in Wide too (Jordan, 2026-11-08); the Classic link stays as the fallback.
    if (mp) { startLinkedWide(mp, game).then((ok) => { if (!ok) startLinked(mp, game); }); return; }
    if (mod === "modded" && (document.querySelector('input[name="view"]:checked') || {}).value === "wide") { startWide(game); return; }
    const s = document.createElement("script");
    s.src = "emu/loader.js";
    document.body.appendChild(s);
  }

