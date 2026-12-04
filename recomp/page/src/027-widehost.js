//@ module: 027-widehost.js
//@ feature: Canvas size = the picture area in the screen's own pixels (checked on resize and turning the phone).
//@ from: v295 page lines 7987-8161
//@ sets: __fullRes __gbaFrame __gbaView __hudB __wideLog
//@ reads: __capF __fxView __gfxLow __gfxSet __hdBpOn __hdPgOn __hdShopOn __mountains __orthanc
  const WideHost = {
    canvas: null, ctx: null, img: null, keys: 1023, audio: null, out: null, audioT: 0, frames: 0, front: 0, d: null,
    attach(getBuf, ptr, d) { this.getBuf = getBuf; this.ptr = ptr; this.d = d; this.st("audioReady", 1); this.st("hostRate", 48000); return true; },
    u32() { const b = this.getBuf(); if (this._b !== b) { this._b = b; this._u = new Uint32Array(b); this._u8 = new Uint8Array(b); this._i16 = new Int16Array(b); } return this._u; },
    ld(k) { return this.u32()[(this.ptr >> 2) + this.d.fields[k]] >>> 0; },
    st(k, v) { if (this.d && this.d.fields[k] !== undefined) this.u32()[(this.ptr >> 2) + this.d.fields[k]] = v >>> 0; },
    detach() { this.st("detached", 1); },
    configure() {}, fullscreenRequest() {}, configureTouch() {}, setPadVisible() {}, haptic() {}, requestSettings() {}, ended() {},
    // Canvas size = the picture area in the screen's own pixels (checked on resize and turning the phone).
    fit() {
      this.fitDue = false;
      const el = this.canvas, r = (el.parentElement || el).getBoundingClientRect(), d = window.devicePixelRatio || 1;
      let W = Math.max(1, Math.round(r.width * d)), H = Math.max(1, Math.round(r.height * d));
      this._gfx = !!(window.__gfxLow && window.__gfxLow()); if (this.sharp && !this.plain) { const cap = window.__gfxLow && window.__gfxLow() ? 860 : window.__fullRes ? 2880 : 1280, k = Math.min(1, cap / Math.max(W, H)); W = Math.max(1, Math.round(W * k)); H = Math.max(1, Math.round(H * k)); }
      // v195: the HD picture has 3 pixels per game pixel; drawing the last lighting pass bigger only costs time (the browser stretches the canvas).
      this.fullW = W; this.fullH = H;
      if (this.sharp && !this.plain && this._sw > 0 && this._sh > 0 && !window.__fullRes) { if (this.keepAspect) { const k3 = Math.min(1, Math.max(3 * this._sw / W, 3 * this._sh / H)); W = Math.max(1, Math.round(W * k3)); H = Math.max(1, Math.round(H * k3)); } else { W = Math.min(W, 3 * this._sw); H = Math.min(H, 3 * this._sh); } }
      if (r.width > 0 && r.height > 0 && (el.width !== W || el.height !== H)) { el.width = W; el.height = H; }
    },
    draw() {
      if (!this.d || !this.canvas) return;
      // v224: the game's last finished picture (RGB, 3 bytes a pixel) for the HD Stats / Skills pages and the HD HUD.
      if (!window.__gbaFrame) { const WH = this; window.__gbaFrame = () => { const u = WH.u32(), b = WH.ptr + WH.d.video + WH.front * WH.d.videoStride; return { u8: new Uint8Array(u.buffer), off: b + WH.d.pixels, w: u[b >> 2], h: u[(b >> 2) + 1] }; }; }
      this.st("keys", this.keys);
      const m = this.ld("middle");
      if (m & 4) { this.st("middle", this.front); this.front = m & 3; this.frames++; } else { this.pumpAudio(); return; }
      if (this.holdT && performance.now() < this.holdT) { this.pumpAudio(); return; }   // picture held still (Undo's redraw flip)
      // v207 (Jordan: sound "isn't matching up ... especially at the forge"): the HD Forge / Shrine / Backpack page covers
      // the whole picture, so don't spend the phone's time drawing it; the game keeps full speed and its sound with it.
      if (window.__hdShopOn || window.__hdBpOn || window.__hdPgOn) { this.pumpAudio(); return; }
      const base = this.ptr + this.d.video + this.front * this.d.videoStride, u = this.u32(), w = u[base >> 2], h = u[(base >> 2) + 1];
      if (w && h && w <= this.d.maxWidth && h <= this.d.maxHeight) {
        // The canvas matches the screen's own pixels and the picture fills the whole game area (Jordan, 2026-11-08).
        // Levels already have the area's shape (the view width is chosen to match); menus (240x160) are stretched.
        let native = false; try { native = !!(this.nativeView && this.nativeView()); } catch (e) {}
        // v196: the small screen (native view) is a camera zoom that eases in and out instead of a snap.
        const full = native && w >= 240 && h >= 160, nowZ = performance.now(), dtZ = Math.min(100, nowZ - (this.zT || nowZ)); this.zT = nowZ;
        let src8 = this._u8, srcOff = base + this.d.pixels; const nB = w * h * 3;
        if (window.__mountains) try { window.__mountains(src8, srcOff, w, h); } catch (e) {}   // v255: Isengard's mountains behind the heroes
        if (window.__orthanc) try { window.__orthanc(src8, srcOff, w, h); } catch (e) {}   // v247: Orthanc's horns over the picture
        if (!full) {
          if (!this.zSaved || this.zSaved.length !== nB) this.zSaved = new Uint8Array(nB);
          this.zSaved.set(src8.subarray(srcOff, srcOff + nB)); this.zSavedT = nowZ; this.zW = w;
          // v246: margins placed from the camera (edges, elevation changes): a slight zoom for depth, not the small screen.
          let held = false; try { held = !!(this.viewHeld && this.viewHeld()); } catch (e) {}
          if (held) this.zHeldT = nowZ;
          const zT = w >= 240 && h >= 160 && nowZ - (this.zHeldT || -1e9) < 600 ? 0.3 : 0, z0 = this.zoom || 0;
          this.zoom = w >= 240 && h >= 160 ? (z0 > 0.3 ? Math.max(zT, z0 - dtZ / 350) : z0 < zT ? Math.min(zT, z0 + dtZ / 900) : Math.max(zT, z0 - dtZ / 900)) : 0;
        } else {
          const fresh = this.zSaved && this.zSaved.length === nB && this.zW === w && nowZ - (this.zSavedT || 0) < 500;
          if (!(this.zoom > 0) && !fresh) this.zoom = 1;   // nothing to zoom from (game start, menus): as before
          this.zoom = Math.min(1, (this.zoom || 0) + dtZ / 350);
          if (this.zoom < 1 && this.zSaved && this.zSaved.length === nB) {   // outer part from the last wide picture
            if (!this.zBuf || this.zBuf.length !== nB) this.zBuf = new Uint8Array(nB);
            const zb = this.zBuf, x0 = (w - 240) >> 1, y0 = (h - 160) >> 1; zb.set(this.zSaved);
            for (let y = 0; y < 160; y++) { const o = ((y0 + y) * w + x0) * 3; zb.set(src8.subarray(srcOff + o, srcOff + o + 720), o); }
            src8 = zb; srcOff = 0;
          }
        }
        const ez = (this.zoom || 0) * (this.zoom || 0) * (3 - 2 * (this.zoom || 0));
        const sx = ((w - 240) >> 1) * ez, sy = (h - 160) * ez * (0.5 + 0.5 * Math.min(1, Math.max(0, (0.6 - (this.zoom || 0)) / 0.3))), sw = w - (w - 240) * ez, sh = h - (h - 160) * ez;
        window.__hudB = full ? (h - 160) >> 1 : 0;   // rows under the HUD (the small screen's HUD sits in the middle)
        if (this.fitDue !== false || this._gfx !== !!(window.__gfxLow && window.__gfxLow()) || this._sw !== w || this._sh !== h || this._fr !== !!window.__fullRes) { this._sw = w; this._sh = h; this._fr = !!window.__fullRes; this.fit(); }
        const CW = this.canvas.width, CH = this.canvas.height;
        let dest = [0, 0, CW, CH];
        // The 2-player game's narrower view keeps its shape (black bars at the sides) instead of stretching.
        if (this.keepAspect && !native && w > 0 && h > 0) { const k = Math.min(CW / w, CH / h), dw = Math.round(w * k), dh = Math.round(h * k); dest = [(CW - dw) >> 1, (CH - dh) >> 1, dw, dh]; }
        window.__gbaView = { w, h, sx, sy, sw, sh, dest, CW, CH };   // v224: where the picture lands (the HD HUD covers the game's own)
        if (window.__fxView) { const on = this.sharp && !this.plain && this.fullW, fx = on ? this.fullW / CW : 1, fy = on ? this.fullH / CH : 1;   // v195: effects stay at full screen size
          window.__fxView(w, h, sx, sy, sw, sh, fx === 1 && fy === 1 ? dest : [dest[0] * fx, dest[1] * fy, dest[2] * fx, dest[3] * fy], Math.round(CW * fx), Math.round(CH * fy), this.canvas); }
        if (this.sharp) {
          // If the picture rate stays under 40 a second with Sharp HD on, this phone can't keep up: plain pixels from then on.
          const now = performance.now();
          if (!this.rateT || document.visibilityState !== "visible") { this.rateT = now; this.rateF = this.frames; }
          else if (now - this.rateT > 4000) {
            const fps = (this.frames - this.rateF) * 1000 / (now - this.rateT);
            // v235: a step down is a trial. Tiers: 0 full screen resolution, 1 3x canvas, 2 Low, 3 raw pixels. If drawing less
            // didn't make the game faster (the engine itself is the limit, e.g. Moria on an iPhone), the step is undone.
            const LG = window.__wideLog || (window.__wideLog = []);
            const setTier = (k) => { this.tier = k; window.__fullRes = k === 0; if (window.__gfxSet && (k >= 2) !== !!(window.__gfxLow && window.__gfxLow())) window.__gfxSet(k >= 2, true); this.plain = k >= 3; this.fitDue = true; };
            if (this.tier === undefined) this.tier = window.__fullRes ? 0 : 1;
            this.noStep = this.noStep || {};
            if (this.tryN !== undefined) {
              this.tryN++; this.trySum += fps;
              if (this.tryN >= 2) {
                const after = this.trySum / this.tryN;
                if (after < 40 && after < this.tryFps * 1.1) { this.noStep[this.tier - 1] = 1; setTier(this.tier - 1); LG.push("graphics step undone (" + this.tryFps.toFixed(1) + " -> " + after.toFixed(1) + "/s), tier " + this.tier); }
                else LG.push("graphics step kept (" + this.tryFps.toFixed(1) + " -> " + after.toFixed(1) + "/s), tier " + this.tier);
                this.tryN = undefined; this.slow = 0;
              }
            } else {
              this.slow = fps < 40 ? (this.slow || 0) + 1 : 0;
              if (this.slow >= 2 && this.tier < 3 && !this.noStep[this.tier]) { this.tryFps = fps; this.tryN = 0; this.trySum = 0; this.slow = 0; setTier(this.tier + 1); LG.push("graphics step down to tier " + this.tier + ", fps " + fps.toFixed(1)); }
            }
            this.rateT = now; this.rateF = this.frames;
          }
          if (window.__capF) window.__capF(this._u8, base + this.d.pixels, w, h);
          const dz = ez > 0 ? [dest[0] - sx * dest[2] / sw, dest[1] - sy * dest[3] / sh, w * dest[2] / sw, h * dest[3] / sh] : dest;   // v196: camera zoom
          this.sharp(src8, srcOff, w, 0, 0, w, h, dz, this.plain);
          this.pumpAudio(); return;
        }
        if (!this.buf) { this.buf = document.createElement("canvas"); this.bctx = this.buf.getContext("2d"); }
        if (this.buf.width !== w || this.buf.height !== h || !this.img) { this.buf.width = w; this.buf.height = h; this.img = this.bctx.createImageData(w, h); }
        const src = this._u8, dst = this.img.data, n = w * h;
        for (let i = 0, s = srcOff, t = 0; i < n; ++i, s += 3, t += 4) { dst[t] = src8[s]; dst[t + 1] = src8[s + 1]; dst[t + 2] = src8[s + 2]; dst[t + 3] = 255; }
        this.bctx.putImageData(this.img, 0, 0);
        const c = this.ctx; c.imageSmoothingEnabled = false;
        c.fillStyle = "#000"; c.fillRect(0, 0, CW, CH);
        c.imageSmoothingEnabled = ez > 0 && ez < 1; c.drawImage(this.buf, sx, sy, sw, sh, dest[0], dest[1], dest[2], dest[3]);
      }
      this.pumpAudio();
    },
    // v184 (Jordan: "Audio is clicky and poppy"): one continuous stream through an AudioWorklet (gbr-stream): resampling
    // carries on from frame to frame, a dry queue fades out instead of cutting off, and sound fades back in once 60 ms
    // is ready. Until the worklet is loaded (or with no AudioWorklet) the old buffer-per-frame way plays.
    streamFor(ac) {
      if (this.sAc === ac) return this.sNode;
      this.sAc = ac; this.sNode = null; this.sPh = 0; this.sLast = 0; this.sQ = 0;
      try {
        if (!ac.audioWorklet || typeof AudioWorkletNode === "undefined") return null;
        const url = URL.createObjectURL(new Blob([__GBR_WORKLET__], { type: "text/javascript" }));
        ac.audioWorklet.addModule(url).then(() => {
          if (this.sAc !== ac) return;
          const node = new AudioWorkletNode(ac, "gbr-stream", { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [1] });
          node.port.onmessage = (e) => { this.sQ = e.data.q; this.aGaps = e.data.gaps; this.aSkips = e.data.skips; };
          node.connect(this.out || ac.destination); this.sNode = node;
        }).catch((e) => { (window.__wideLog || (window.__wideLog = [])).push("sound stream: " + e); });
      } catch (e) {}
      return null;
    },
    pumpAudio() {
      const d = this.d; let r = this.ld("audioRead"); const w = this.ld("audioWrite");
      if (this.ld("resetRequest") !== this.ld("resetAck")) { this.st("audioRead", w); this.st("resetAck", this.ld("resetRequest")); try { if (this.sNode) this.sNode.port.postMessage("reset"); } catch (e) {} return; }
      const ac = this.audio;
      if (!ac || ac.state !== "running") { if (r !== w) this.aDrop = (this.aDrop || 0) + 1; this.st("audioRead", w); return; }
      const sn = this.streamFor(ac);
      if (sn) {
        while (r !== w) {
          this.aPlay = (this.aPlay || 0) + 1;
          const p = this.ptr + d.audio + (r & (d.audioSlots - 1)) * d.audioStride, u = this.u32(), n = u[p >> 2], rate = u[(p >> 2) + 1]; r = (r + 1) >>> 0;
          if (n < 1 || n > d.audioSamples || !rate) continue;
          const pcm = this._i16.subarray((p + 12) >> 1, ((p + 12) >> 1) + n);
          if (!(this.aPlay & 63)) { let pk = this.aPeak || 0; for (let i = 0; i < n; i += 8) { const v = pcm[i] < 0 ? -pcm[i] : pcm[i]; if (v > pk) pk = v; } this.aPeak = pk; }
          // Same catch-up as before: 1% faster while more than 0.14 s waits. Resampling runs across frames: position x
          // counts from the previous frame's last sample (0) through this frame's samples (1..n).
          const step = rate / ac.sampleRate * (1 + Math.max(-0.01, Math.min(0.03, (this.sQ / ac.sampleRate - 0.07) * 0.3)));   // v207: aim at 70 ms queued
          const out = new Float32Array(Math.ceil((n - this.sPh) / step) + 1); let k = 0, x = this.sPh;
          for (; x < n; x += step) { const j = x | 0, f = x - j, a = j ? pcm[j - 1] : this.sLast, b = pcm[j]; out[k++] = (a + (b - a) * f) / 32768; }
          this.sPh = x - n; this.sLast = pcm[n - 1];
          if (k) { const blk = k === out.length ? out : out.slice(0, k); sn.port.postMessage(blk, [blk.buffer]); this.sQ += k; }
        }
        this.audioT = ac.currentTime + this.sQ / ac.sampleRate;
        this.st("audioRead", r); return;
      }
      while (r !== w) {
        this.aPlay = (this.aPlay || 0) + 1;
        const p = this.ptr + d.audio + (r & (d.audioSlots - 1)) * d.audioStride, u = this.u32(), n = u[p >> 2], rate = u[(p >> 2) + 1]; r = (r + 1) >>> 0;
        if (n < 1 || n > d.audioSamples || !rate) continue;
        const pcm = this._i16.subarray((p + 12) >> 1, ((p + 12) >> 1) + n);
        if (!(this.aPlay & 63)) { let pk = this.aPeak || 0; for (let i = 0; i < n; i += 8) { const v = pcm[i] < 0 ? -pcm[i] : pcm[i]; if (v > pk) pk = v; } this.aPeak = pk; }
        const outN = Math.max(1, Math.round(n * ac.sampleRate / rate));
        // The engine runs one game frame per screen refresh (0.45% fast on a 60 Hz screen), so sound arrives a little
        // quicker than it plays. When it piles up, play 1% faster until it catches up instead of cutting it off.
        const ahead = this.audioT - ac.currentTime, fast = ahead > 0.14 ? 1.01 : 1;
        const outN2 = Math.max(1, Math.round(outN / fast));
        const buf = ac.createBuffer(1, outN2, ac.sampleRate), ch = buf.getChannelData(0), step = rate / ac.sampleRate * fast;
        for (let i = 0; i < outN2; ++i) { const x = i * step, j = x | 0, f = x - j, a = pcm[j] || 0, b = pcm[Math.min(n - 1, j + 1)] || 0; ch[i] = (a + (b - a) * f) / 32768; }
        const now = ac.currentTime;
        if (this.audioT < now + 0.02 || this.audioT > now + 0.3) this.audioT = now + 0.08;
        const s = ac.createBufferSource(); s.buffer = buf; s.connect(this.out || ac.destination); s.start(this.audioT); this.audioT += outN2 / ac.sampleRate;
      }
      this.st("audioRead", r);
    },
  };
  const __GBR_WORKLET__ = 'class GbrStream extends AudioWorkletProcessor {\n  constructor() { super(); this.q = []; this.off = 0; this.n = 0; this.on = false; this.last = 0; this.fade = 0; this.k = 0; this.gaps = 0;\n    this.port.onmessage = (e) => { if (e.data === "reset") { this.q = []; this.n = 0; this.off = 0; this.on = false; return; } this.q.push(e.data); this.n += e.data.length;\n      if (this.n > sampleRate * 0.2) { while (this.n > sampleRate * 0.08 && this.q.length > 1) { const b = this.q.shift(); this.n -= b.length - this.off; this.off = 0; } this.fade = 0; this.skips = (this.skips || 0) + 1; } }; }\n  process(inputs, outputs) {\n    const out = outputs[0], o = out[0], N = o.length;\n    if (!this.on && this.n >= sampleRate * 0.06) { this.on = true; this.fade = 0; }\n    for (let i = 0; i < N; i++) {\n      if (this.on && this.n > 0) {\n        const b = this.q[0]; let v = b[this.off++]; this.n--; if (this.off >= b.length) { this.q.shift(); this.off = 0; }\n        if (this.fade < 1) { this.fade = Math.min(1, this.fade + 1 / 256); v = this.last + (v - this.last) * this.fade; }\n        o[i] = this.last = v;\n      } else {\n        if (this.on) { this.on = false; this.gaps++; }\n        this.last *= 0.985; o[i] = this.last;\n      }\n    }\n    for (let c = 1; c < out.length; c++) out[c].set(o);\n    if (++this.k % 8 === 0) this.port.postMessage({ q: this.n, gaps: this.gaps, skips: this.skips || 0 });\n    return true;\n  }\n}\nregisterProcessor("gbr-stream", GbrStream);';
