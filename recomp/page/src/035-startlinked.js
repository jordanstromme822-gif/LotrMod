//@ module: 035-startlinked.js
//@ feature: Sound: this player's GBA only.
//@ from: v295 page lines 9741-9894
//@ iwram: 0x3D9A 0x3F46 0x5820
//@ sets: __mp __mpAudio
//@ reads: __cloudSaved __preAudio
//@ elements: bootCover drop game mpBanner
  async function startLinked(mp, game) {
    const s = mp.session, me = s.me, other = 1 - me, room = s.room;
    const say = (t) => { $("mpBanner").textContent = t; $("mpBanner").hidden = !t; };
    say("Starting the link…");
    const cv = document.createElement("canvas"); cv.width = 240; cv.height = 160; cv.id = "mpCanvas"; $("game").appendChild(cv);
    const g2d = cv.getContext("2d"), img = g2d.createImageData(240, 160), px = new Uint32Array(img.data.buffer);
    let M;
    try {
      if (!window.LinkGBA) await new Promise((res, rej) => { const sc = document.createElement("script"); sc.src = "emu/link.js"; sc.onload = res; sc.onerror = rej; document.body.appendChild(sc); });
      M = await window.LinkGBA({ locateFile: (f) => "emu/" + f });
    } catch (e) { say("Couldn't load the 2-player emulator. Reload the page and try again."); return; }
    const put = (b) => { const p = M._lk_alloc(Math.max(1, b.length)); M.HEAPU8.set(b, p); return p; };
    const ac = window.__preAudio || null, rate = ac ? ac.sampleRate : 48000;
    const sv = s.savBytes;
    if (M._lk_init(put(game), game.length, put(sv[0]), sv[0].length, put(sv[1]), sv[1].length, rate) !== 0) { say("The 2-player emulator couldn't start this game."); return; }

    // Sound: this player's GBA only.
    const ring = new Int16Array(rate * 2), cap = ring.length / 2; let rw = 0, rr = 0;
    if (ac) {
      try {
        const node = ac.createScriptProcessor(2048, 0, 2), lp = ac.createBiquadFilter(), gain = ac.createGain();
        lp.type = "lowpass"; lp.frequency.value = 7200; gain.gain.value = 1.1;
        node.onaudioprocess = (e) => {
          const L = e.outputBuffer.getChannelData(0), R = e.outputBuffer.getChannelData(1);
          for (let i = 0; i < L.length; i++) {
            if (rr !== rw) { L[i] = ring[rr * 2] / 32768; R[i] = ring[rr * 2 + 1] / 32768; rr = (rr + 1) % cap; } else { L[i] = R[i] = 0; }
          }
        };
        node.connect(lp); lp.connect(gain); gain.connect(ac.destination); window.__mpAudio = node; ac.resume().catch(() => {});
      } catch (e) {}
    }
    const pushAudio = () => {
      const n = M._lk_audio(me, other), p = M._lk_audio_buf() >> 1, h = M.HEAP16;
      const queued = (rw - rr + cap) % cap; if (queued > rate * 0.2) return; // too far ahead: drop rather than lag
      for (let i = 0; i < n; i++) { const nx = (rw + 1) % cap; if (nx === rr) break; ring[rw * 2] = h[p + i * 2]; ring[rw * 2 + 1] = h[p + i * 2 + 1]; rw = nx; }
    };
    const draw = () => {
      const p = M._lk_video(me);
      px.set(new Uint32Array(M.HEAPU8.buffer, p, 240 * 160));
      for (let i = 0; i < px.length; i++) px[i] |= 0xff000000;
      g2d.putImageData(img, 0, 0);
    };

    // Buttons. The Play Room's own controls (joystick, buttons, Skills toggle) drive this through a stand-in
    // for the usual emulator, so they work the same as in solo play.
    let held = 0, qsWant = false, frame = 0, sent = -1;
    const mine = new Map(), theirs = new Map(), myHash = new Map(); let theirHash = null, peerSeen = false, gone = false;
    const fake = {
      started: true,
      Module: { get HEAPU8() { return M.HEAPU8; }, AL: null },
      gameManager: {
        simulateInput: (p, id, v) => { const b = LIBRETRO_TO_GBA[id]; if (!b) return; held = v ? (held | b) : (held & ~b); },
        getFrameNum: () => frame,
        saveSaveFiles: () => {},
        getSaveFile: () => { const p = M._lk_save(me), n = M._lk_save_len(); const out = M.HEAPU8.slice(p, p + n); M._lk_free(p); return out; },
        getSaveFilePath: () => "", loadSaveFiles: () => {}, restart: () => {}, setVariable: () => {},
        toggleFastForward: () => {}, setFastForwardRatio: () => {},
        mpQs: () => { qsWant = true; },
      },
      changeSettingOption: () => {}, enableShader: () => {}, play: () => {},
    };
    window.__mp = { iwram: () => M._lk_iwram(me), frame: () => frame, M, net: () => ({ rtt: Math.round(rtt), delay }) };
    window.EJS_emulator = fake;
    try { window.EJS_onGameStart(); } catch (e) {}
    // Keyboard (PC): same keys as solo play.
    const KEYS = { ArrowUp: 4, ArrowDown: 5, ArrowLeft: 6, ArrowRight: 7, z: 8, x: 0, Enter: 3, v: 2, q: 10, e: 11 };
    const key = (e, v) => {
      let id = KEYS[e.key.length === 1 ? e.key.toLowerCase() : e.key]; if (id === undefined) return; e.preventDefault();
      if (id === 0 || id === 8 || id === 10 || id === 11) { const b = document.querySelector('#pad .btn[data-in="' + id + '"]'); if (b && b.__press) { if (!e.repeat) b.__press(v); return; } }
      fake.gameManager.simulateInput(0, id, v);
    };
    window.addEventListener("keydown", (e) => key(e, 1)); window.addEventListener("keyup", (e) => key(e, 0));
    // Saves: the backup above uploads this player's save; mark it so solo play picks it up next time on this device.
    let lastCloud = window.__cloudSaved || 0;
    setInterval(() => { if ((window.__cloudSaved || 0) !== lastCloud) { lastCloud = window.__cloudSaved; try { localStorage.setItem("rotk-mp-newer", s.mod); } catch (e) {} } }, 1000);

    const applyQs = (k, p) => { if (!(k & QS_BIT)) return; const b = M._lk_iwram(p), h = M.HEAPU8; h[b + 0x5820] |= 8; h[b + 0x3D9A] |= 2; h[b + 0x3F46] |= 2; };
    const theirRole = me ? "h" : "g";
    room.onPeers(() => {
      const p = room.peers().find((q) => !q.sameTab && q.presence && q.presence.role === theirRole);
      if (!p) { if (peerSeen && !gone) { gone = true; say("Your friend left the game."); } return; }
      peerSeen = true;
      const pr = p.presence;
      if (typeof pr.f === "number" && Array.isArray(pr.k)) {
        const from = pr.f - pr.k.length + 1;
        for (let i = 0; i < pr.k.length; i++) if (from + i >= frame && !theirs.has(from + i)) theirs.set(from + i, pr.k[i] | 0);
      }
      if (pr.hs && typeof pr.hs.f === "number") theirHash = pr.hs;
      if (typeof pr.pi === "number") echo = pr.pi;
      if (typeof pr.po === "number" && pr.po === pingId && pingAt) { const r = performance.now() - pingAt; rtt = rtt ? rtt * 0.7 + r * 0.3 : r; pingAt = 0; }
    });
    // Input delay follows the connection: each player's buttons are scheduled far enough ahead to reach the
    // other side in time (half the round trip, plus a little for the room's ~30 updates a second).
    let lastPub = 0, hs = null, echo = null, pingId = 0, pingAt = 0, lastPing = 0, rtt = 0, delay = MP.delay;
    const publish = (now) => {
      if (now - lastPub < 30) return; lastPub = now;
      if (!pingAt && now - lastPing > 500) { pingId++; pingAt = now; lastPing = now; }
      else if (pingAt && now - pingAt > 3000) pingAt = 0;
      if (rtt) delay = Math.max(4, Math.min(24, Math.round(rtt / 2 / 16.74) + 3));
      const from = Math.max(0, sent - MP.keep + 1), k = [];
      for (let f = from; f <= sent; f++) k.push(mine.get(f) | 0);
      room.presence({ f: sent, k, hs, pi: pingId, po: echo }).catch(() => {});
    };
    const step = 1000 / 59.7275; let acc = 0, last = performance.now(), waitSince = 0;
    say(""); $("bootCover").classList.add("gone");
    const tick = (now) => {
      acc += Math.min(100, now - last); last = now;
      while (sent < frame + delay) { sent++; let k = held; if (qsWant) { k |= QS_BIT; qsWant = false; } mine.set(sent, k); }
      publish(now);
      let ran = 0;
      while (acc >= step && ran < 4) {
        const a = mine.get(frame), b = theirs.get(frame);
        if (a === undefined || b === undefined) { acc = Math.min(acc, step); break; }
        const k0 = me === 0 ? a : b, k1 = me === 0 ? b : a;
        applyQs(k0, 0); applyQs(k1, 1);
        M._lk_frame(k0 & 0x3ff, k1 & 0x3ff);
        pushAudio();
        mine.delete(frame - 300); theirs.delete(frame - 300);
        frame++; acc -= step; ran++;
        if (frame % 120 === 0) { const h = M._lk_hash() >>> 0; myHash.set(frame, h); myHash.delete(frame - 1200); hs = { f: frame, h }; }
      }
      if (ran) { draw(); waitSince = 0; if (!gone && $("mpBanner").textContent.startsWith("Waiting")) say(""); }
      else if (!gone) { if (!waitSince) waitSince = now; else if (now - waitSince > 1500) say("Waiting for your friend…"); }
      if (theirHash && myHash.has(theirHash.f)) { if (myHash.get(theirHash.f) !== theirHash.h && !gone) say("Your games fell out of step. Both of you reload the page and link up again."); theirHash = null; }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  if (matchMedia("(pointer: coarse)").matches || "ontouchstart" in window) document.body.classList.add("touch");
  // Classic fills the game area too (Jordan, 2026-11-08: "stretch Classic"). The emulator keeps the GBA's 3:2 shape and
  // centres it in its canvas; stretching the canvas by the size of the black bars makes the picture fill the area.
  const fitClassic = () => {
    const g = $("game"), c = g && g.querySelector("canvas.ejs_canvas");
    if (!c || document.body.classList.contains("wide-view")) return;
    const W = c.clientWidth, H = c.clientHeight; if (!W || !H) return;
    const pw = Math.min(W, H * 1.5), ph = pw / 1.5, t = "scale(" + (W / pw).toFixed(4) + "," + (H / ph).toFixed(4) + ")";
    if (c.style.transform !== t) { c.style.transformOrigin = "50% 50%"; c.style.transform = t; g.style.overflow = "hidden"; }
  };
  window.addEventListener("resize", fitClassic); setInterval(fitClassic, 1000);
  function goFullscreen() {
    const el = document.documentElement;
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (!req || document.fullscreenElement) return;
    try {
      const p = req.call(el, { navigationUI: "hide" });
      if (p && p.then) p.then(() => { try { screen.orientation.lock("landscape").catch(() => {}); } catch (e) {} }).catch(() => {});
    } catch (e) {}
  }
  // Drag and drop onto the file box
  const drop = $("drop");
  ["dragenter", "dragover"].forEach((t) => drop.addEventListener(t, (e) => { e.preventDefault(); drop.classList.add("drag"); }));
  ["dragleave", "drop"].forEach((t) => drop.addEventListener(t, () => drop.classList.remove("drag")));
})();
