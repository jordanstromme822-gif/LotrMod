//@ module: 020-makesharphd.js
//@ feature: v235: the 3x HD picture is scaled to the screen's own pixels here (Catmull-Rom + contrast-adaptive sharpening).
//@ from: v295 page lines 6168-6607
//@ sets: __auraLast __gdOff __rotkLookSnap __shOff __wideLog
//@ reads: __aliveDbg __aliveOff __auraS __auraX __gdDbg __gfxLow __hudB __lbGlow __preOff __rotkLook __shDbg __shTagsDbg __sharpK __shieldFrac __torchFX __trapOff __upOff __wideM
  function makeSharpHD(gl) {
    try {
      const src = {}; for (const r of SCALEFX_PRESET.resources) src[r.name] = r.type === "base64" ? atob(r.value) : r.value;
      src["rotk-enhance.glsl"] = ROTK_ENHANCE_GLSL;
      const order = ["rotk-enhance.glsl", "scalefx-pass0.glsl", "scalefx-pass1.glsl", "scalefx-pass2.glsl", "scalefx-pass3.glsl", "scalefx-pass4.glsl"];
      const floatFB = !!gl.getExtension("EXT_color_buffer_float") || !!gl.getExtension("EXT_color_buffer_half_float");
      const sh = (type, text) => { const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
      const prog = (text) => {
        const body = text.replace(/^\s*#version[^\n]*\n/, "").replace(/uniform\s+COMPAT_PRECISION\s+/g, "uniform highp ");
        const p = gl.createProgram();
        gl.attachShader(p, sh(gl.VERTEX_SHADER, "#version 300 es\n#define VERTEX\n" + body));
        gl.attachShader(p, sh(gl.FRAGMENT_SHADER, "#version 300 es\nprecision highp float;\nprecision highp int;\n#define FRAGMENT\n" + body));
        gl.bindAttribLocation(p, 0, "VertexCoord"); gl.bindAttribLocation(p, 1, "TexCoord");
        gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
        const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
        for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
        return { p, u };
      };
      const BLIT = "#if defined(VERTEX)\nin vec4 VertexCoord; in vec4 TexCoord; out vec2 v; uniform mat4 MVPMatrix;\nvoid main(){ gl_Position = MVPMatrix * VertexCoord; v = TexCoord.xy; }\n#else\nprecision highp float; in vec2 v; out vec4 o; uniform sampler2D Texture;\nvoid main(){ o = vec4(texture(Texture, v).rgb, 1.0); }\n#endif\n";
      const passes = order.map((n) => prog(src[n])), blit = prog(BLIT);
      // v235: the 3x HD picture is scaled to the screen's own pixels here (Catmull-Rom + contrast-adaptive sharpening).
      const UPSCALE = "#if defined(VERTEX)\nin vec4 VertexCoord; in vec4 TexCoord; out vec2 v; uniform mat4 MVPMatrix;\nvoid main(){ gl_Position = MVPMatrix * VertexCoord; v = TexCoord.xy; }\n#else\nprecision highp float; in vec2 v; out vec4 o; uniform sampler2D Texture; uniform vec2 TexSize; uniform float Up; uniform float Sharp;\nvec3 T(vec2 p){ return texture(Texture, p).rgb; }\nvec3 cr(vec2 uv){ vec2 sp = uv * TexSize, t1 = floor(sp - 0.5) + 0.5, f = sp - t1;\n  vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f);\n  vec2 w12 = w1 + w2, a = (t1 - 1.0) / TexSize, b = (t1 + w2 / w12) / TexSize, c = (t1 + 2.0) / TexSize;\n  float k0 = w12.x * w0.y, k1 = w0.x * w12.y, k2 = w12.x * w12.y, k3 = w3.x * w12.y, k4 = w12.x * w3.y;\n  return (T(vec2(b.x, a.y)) * k0 + T(vec2(a.x, b.y)) * k1 + T(b) * k2 + T(vec2(c.x, b.y)) * k3 + T(vec2(b.x, c.y)) * k4) / (k0 + k1 + k2 + k3 + k4); }\nvoid main(){ vec2 px = 1.0 / TexSize; vec3 c = Up > 1.02 ? cr(v) : T(v);\n  vec3 n = T(v - vec2(0.0, px.y)), s = T(v + vec2(0.0, px.y)), e = T(v + vec2(px.x, 0.0)), w = T(v - vec2(px.x, 0.0));\n  vec3 mn = min(min(min(n, s), min(e, w)), c), mx = max(max(max(n, s), max(e, w)), c);\n  vec3 amp = sqrt(clamp(min(mn, 2.0 - mx) / max(mx, vec3(1e-4)), 0.0, 1.0)), k = -amp * mix(0.125, 0.2, Sharp);\n  vec3 r = (c + k * (n + s + e + w)) / (1.0 + 4.0 * k);\n  o = vec4(clamp(r, mn, mx), 1.0); }\n#endif\n";
      let upP = null; try { upP = prog(UPSCALE); } catch (e) { upP = null; (window.__wideLog || (window.__wideLog = [])).push("upscale: " + (e && e.message || e)); }
      let skP = null; try { skP = prog(SKIN_GLSL); } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("skin glsl: " + (e && e.message || e)); }
      let skT = null, skOut = null, skFB = null, lutT = null, atlT = null, skW = 0, skH = 0, ep = 0;
      const lut = new Uint16Array(65536), stamp = new Uint32Array(65536);
      const fnv = (u8, a, n) => { let h = 0x811c9dc5; for (let i = 0; i < n; i++) h = Math.imul(h ^ u8[a + i], 0x01000193); return (h >>> 0).toString(16).padStart(8, "0"); };
      const skinPass = (heap, stride, sx, sy, w, h, srcTex) => {
        const M = window.__wideM; if (!skP || !SKIN.on || !SKIN.img || !M || !M._rotk_skin_slot) return srcTex;
        if (!M.__skinOn) { M._rotk_skin(1); M.__skinOn = 1; }
        const ptr = M._rotk_skin_slot(WideHost.front); if (!ptr) return srcTex;
        if (!atlT) { atlT = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, atlT); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, SKIN.img);
          for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
          lutT = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, lutT); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16UI, 256, 256, 0, gl.RED_INTEGER, gl.UNSIGNED_SHORT, null);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); }
        if (skW !== w || skH !== h) {
          if (skT) { gl.deleteTexture(skT); gl.deleteTexture(skOut); gl.deleteFramebuffer(skFB); }
          skW = w; skH = h; skT = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, skT); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32UI, w, h, 0, gl.RED_INTEGER, gl.UNSIGNED_INT, null);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
          skOut = tex(w * 3, h * 3, "rgba", gl.LINEAR); skFB = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, skFB);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, skOut, 0);
        }
        // Which atlas cell each (VRAM tile, palette bank) on screen uses, worked out again every picture.
        const u8 = heap, u32 = new Uint32Array(u8.buffer), vr = M._rotk_vram(), pl = M._rotk_pal(), base = ptr >> 2;
        ep = (ep + 1) >>> 0; if (!ep) { stamp.fill(0); ep = 1; }
        for (let y = 0; y < h; y++) for (let i = base + (y + sy) * stride + sx, e = i + w; i < e; i++) {
          const t = u32[i]; if (!(t >>> 31)) continue;
          const li = ((t >>> 12) & 15) * 4096 + (t & 4095); if (stamp[li] === ep) continue; stamp[li] = ep;
          const c256 = (t >>> 16) & 1, obj = (t >>> 25) & 1, slot = t & 4095;
          const k = fnv(u8, vr + slot * 32, c256 ? 64 : 32) + fnv(u8, pl + (obj ? 0x200 : 0) + (c256 ? 0 : ((t >>> 12) & 15) * 32), c256 ? 512 : 32) + c256;
          lut[li] = SKIN.map.get(k) || 0;
        }
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, lutT); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 256, gl.RED_INTEGER, gl.UNSIGNED_SHORT, lut);
        gl.bindTexture(gl.TEXTURE_2D, skT); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, stride); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, sx); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, sy);
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RED_INTEGER, gl.UNSIGNED_INT, u32, base);
        gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
        const u = skP.u; gl.useProgram(skP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, skFB); gl.viewport(0, 0, w * 3, h * 3);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, srcTex); gl.uniform1i(u.Texture, 0);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, skT); gl.uniform1i(u.Tags, 1);
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, lutT); gl.uniform1i(u.Lut, 2);
        gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, atlT); gl.uniform1i(u.Atlas, 3);
        gl.uniformMatrix4fv(u.MVPMatrix, false, MVP); gl.uniform2f(u.GameSize, w, h); gl.uniform2f(u.AtlasSize, SKIN.img.width, SKIN.img.height);
        gl.uniform1f(u.Per, SKIN.per); gl.uniform1f(u.Mix, 1);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        for (const i of [1, 2, 3]) { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, null); }
        gl.activeTexture(gl.TEXTURE0);
        return skOut;
      };
      let glowP = null, finP = null, linS = null;
      try { glowP = prog(LIGHT_GLOW); finP = prog(LIGHT_FINAL); linS = gl.createSampler(); gl.samplerParameteri(linS, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.samplerParameteri(linS, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.samplerParameteri(linS, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.samplerParameteri(linS, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
      catch (e) { glowP = null; (window.__wideLog || (window.__wideLog = [])).push("light: " + (e && e.message || e)); }
      let aliveP = null; try { if (glowP) aliveP = prog(ALIVE_GLSL); } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("alive: " + (e && e.message || e)); }
      let preP = null, fin2 = null, pT = [], pF = null;
      try { if (glowP) { preP = prog(PRELIGHT_GLSL); fin2 = prog(LIGHT_FINAL2); } } catch (e) { preP = fin2 = null; (window.__wideLog || (window.__wideLog = [])).push("prelight: " + (e && e.message || e)); }
      let canP = null; try { if (aliveP) canP = prog(CANOPY_GLSL); } catch (e) { aliveP = null; (window.__wideLog || (window.__wideLog = [])).push("canopy: " + (e && e.message || e)); }
      let aT = null, aF = null, cT = null, cF = null;
      let shP = null; try { if (glowP) shP = prog(SHADOW_GLSL); } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("shadow: " + (e && e.message || e)); }
      let shT = null, shF = null, hmT = null, hmB = null, kk = null, ob = null, shOn = 0;
      let gdP = null; try { if (glowP) gdP = prog(GROUND_GLSL); } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("ground: " + (e && e.message || e)); }
      let gdT = null, gdF = null, gdOn = 0, hmPre = 0;
      // Height map for the shadow pass, from the engine's tile tags of the shown picture (see SHADOW_GLSL).
      const shadowTags = () => {
        if (window.__shTagsDbg) return [window.__shTagsDbg, 0];
        const M = window.__wideM; if (!M || !M._rotk_skin_slot || !M._rotk_skin) return null;
        if (!M.__shTagOn) { M._rotk_skin(1); M.__shTagOn = 1; return null; }
        const ptr = M._rotk_skin_slot(WideHost.front); if (!ptr) return null;
        return [new Uint32Array(M.HEAPU8.buffer), ptr >> 2];
      };
      const buildHm = (u, b0, heap, off, stride, sx, sy, w, h, hudRows) => {
        const n = w * h; if (!hmB || hmB.length !== n * 2) { hmB = new Uint8Array(n * 2); kk = new Uint8Array(n); ob = new Uint8Array(n); }
        const yEnd = h - hudRows; let tall = 0;
        // 1. what each pixel is: 2 = sprite, 1 = walk-behind scenery (BG2: tile slots 1024-1535), 0 = ground
        for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
          let k = 0;
          if (y < yEnd) {
            const i = (y + sy) * stride + x + sx, t = u[b0 + i];
            if (t >>> 31) {
              if ((t >>> 25) & 1) {
                if (!((t >>> 26) & 1)) {   // see-through sprites, flames and spells cast no shadow
                  const pi = off + i * 3, r = heap[pi], g = heap[pi + 1], bb = heap[pi + 2], mx = Math.max(r, g, bb), mn = Math.min(r, g, bb);
                  k = (mx > 215 && mx - mn > 0.55 * mx) || (r > 200 && bb < 90 && r - bb > 130 && g > 60) ? 0 : 2;
                }
              } else { const sl = t & 4095; k = sl >= 1024 && sl < 1536 ? 1 : 0; }
            }
          }
          kk[y * w + x] = k; { const t = y < yEnd ? u[b0 + (y + sy) * stride + x + sx] : 0; ob[y * w + x] = !(t >>> 31) ? 0 : ((t >>> 25) & 1) ? 1 : (t & 4095) >= 1536 ? 2 : (t & 4095) >= 512 && (t & 4095) < 1024 ? 3 : 0; }
        }
        // 2. runs up each column from the foot (gaps of up to 2 pixels bridged); R = run length, G = kind
        for (let x = 0; x < w; x++) {
          let run = 0, kind = 0, gap = 0, bot = -1, thin = true;
          const end = (top) => {   // rain and other 1-pixel-wide sprite bits shorter than 14 rows cast nothing
            if (kind === 2 && thin && run < 14) for (let yy = bot; yy >= top; yy--) { const q = (yy * w + x) * 2; hmB[q] = 0; hmB[q + 1] = 0; }
          };
          for (let y = h - 1; y >= 0; y--) {
            const o = (y * w + x) * 2, k = kk[y * w + x];
            if (k) {
              if (k === kind && gap <= 2) run += gap + 1; else { if (kind) end(y + 1 + gap); run = 1; kind = k; bot = y; thin = true; }
              gap = 0; hmB[o] = run > 255 ? 255 : run; hmB[o + 1] = k * 100; tall++;
              if (k === 2 && thin && ((x > 0 && kk[y * w + x - 1] === 2) || (x < w - 1 && kk[y * w + x + 1] === 2))) thin = false;
            } else {
              if (kind && ++gap > 2) { end(y + gap); kind = 0; run = 0; }
              hmB[o] = 0; hmB[o + 1] = 0;
            }
          }
          if (kind) end(0);
        }
        // 3. A long straight bottom edge (12+ feet in a row) is where a wall or roof top was cut onto the walk-behind
        // layer, not a real foot: those runs don't cast (else wall tops throw hard boxes onto their own wall faces).
        // Small breaks (rain, a sprite in front) and 1-pixel steps still count as one edge.
        const foot = (x, y) => y >= 0 && y < h && hmB[(y * w + x) * 2] === 1 && hmB[(y * w + x) * 2 + 1] === 100;
        const near = (x, y) => foot(x, y) || foot(x, y - 1) || foot(x, y + 1);
        const flag = (x, y) => { for (let yy = y, g = 0; yy >= 0; yy--) { const q = (yy * w + x) * 2; if (hmB[q + 1] === 100) { hmB[q + 1] = 120; g = 0; } else if (hmB[q + 1] === 0 && g < 2) g++; else break; } };
        for (let y = 0; y < yEnd; y++) {
          let x = 0;
          while (x < w) {
            if (!foot(x, y)) { x++; continue; }
            let e = x + 1, last = x; while (e < w && e - last <= 3) { if (near(e, y)) last = e; e++; }
            let ex = 0; for (let xx = x; xx <= last; xx++) if (foot(xx, y)) ex++;   // straight: most feet on this exact row
            // and the picture carries on across the edge (a wall face below a cut top), unlike a pillar or tree standing on the ground
            let dIn = 0, dOut = 0;
            if (last - x >= 11 && ex >= 0.75 * (last - x + 1) && y >= 1 && y + 1 < yEnd) for (let xx = x; xx <= last; xx++) if (foot(xx, y)) {
              const a = off + ((y + sy - 1) * stride + xx + sx) * 3, b = a + stride * 3, c = b + stride * 3;
              for (let ch = 0; ch < 3; ch++) { dIn += Math.abs(heap[a + ch] - heap[b + ch]); dOut += Math.abs(heap[b + ch] - heap[c + ch]); }
            }
            if (last - x >= 11 && ex >= 0.75 * (last - x + 1) && dOut <= 1.5 * dIn + 12 * ex) for (let xx = x; xx <= last; xx++) for (const dy of [-1, 0, 1]) if (foot(xx, y + dy)) flag(xx, y + dy);
            x = last + 1;
          }
        }
        // 4. thin slivers of the same cut top (1-3 px columns whose foot sits off the edge row) follow their neighbours
        for (let x = 0; x < w; x++) {
          let y = yEnd - 1;
          while (y >= 0) {
            if (hmB[(y * w + x) * 2 + 1] !== 100) { y--; continue; }
            let top = y, nb = 0;
            while (top >= 0 && hmB[(top * w + x) * 2 + 1] === 100) {
              for (let dx = -3; dx <= 3; dx++) { const xx = x + dx; if (dx && xx >= 0 && xx < w && hmB[(top * w + xx) * 2 + 1] === 120) { nb++; break; } }
              top--;
            }
            if (nb >= 0.4 * (y - top)) for (let yy = y; yy > top; yy--) hmB[(yy * w + x) * 2 + 1] = 121;
            y = top;
          }
        }
        // 5. specks: sprite pixels 1 px wide with at most 6 rows (rain, drips, sparks on the floor)
        for (let x = 0; x < w; x++) {
          let y = 0;
          while (y < yEnd) {
            const i = y * w + x;
            if (ob[i] !== 1 || (x > 0 && ob[i - 1] === 1) || (x < w - 1 && ob[i + 1] === 1)) { y++; continue; }
            let e = y; while (e < yEnd && ob[e * w + x] === 1 && !(x > 0 && ob[e * w + x - 1] === 1) && !(x < w - 1 && ob[e * w + x + 1] === 1)) e++;
            const above = y > 0 && ob[(y - 1) * w + x] === 1, below = e < yEnd && ob[e * w + x] === 1;
            if (e - y <= 6 && !above && !below) for (let yy = y; yy < e; yy++) { const q = (yy * w + x) * 2; hmB[q] = 0; hmB[q + 1] = 40; }
            y = e;
          }
        }
        // 6. lone dots on the top text layer (rain splashes drawn there): 2 or fewer such pixels in their 3x3
        for (let y = 1; y < yEnd - 1; y++) for (let x = 1; x < w - 1; x++) {
          const o0 = ob[y * w + x], q0 = (y * w + x) * 2 + 1;
          if (o0 === 1 && hmB[q0] === 0) hmB[q0] = 20;        // see-through sprites, flames, spells: left alone
          if (o0 === 3 && hmB[q0] === 0) hmB[q0] = 5;         // decal layer (bodies, paths, rubble): cleaned more gently
          if (kk[y * w + x] === 1) {   // splash dots that land on the walk-behind layer
            let nk = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (kk[(y + dy) * w + x + dx] === 1) nk++;
            if (nk <= 3) { hmB[q0 - 1] = 0; hmB[q0] = 40; }
          }
          if (o0 !== 2) continue;
          let nb = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (ob[(y + dy) * w + x + dx] === 2) nb++;
          const q = (y * w + x) * 2; if (nb <= 5) { hmB[q] = 0; hmB[q + 1] = 40; } else if (hmB[q + 1] === 0) hmB[q + 1] = 20;   // 20: text/menus, left alone
        }
        return tall;
      };
      const cur = JSON.parse(JSON.stringify(LIGHT_LOOKS.looks.menu));
      const ease = () => { const t = window.__rotkLook || LIGHT_LOOKS.looks.menu, e = window.__rotkLookSnap ? 1 : 0.06; window.__rotkLookSnap = 0; for (const k in cur) { if (Array.isArray(cur[k])) for (let j = 0; j < 3; j++) cur[k][j] += (t[k][j] - cur[k][j]) * e; else cur[k] += (t[k] - cur[k]) * e; } };
      const vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
      const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      for (const loc of [0, 1]) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0); }
      const MVP = new Float32Array([2, 0, 0, 0, 0, 2, 0, 0, 0, 0, 1, 0, -1, -1, 0, 1]);
      const MVP_FLIP = new Float32Array([2, 0, 0, 0, 0, -2, 0, 0, 0, 0, 1, 0, -1, 1, 0, 1]);
      const tex = (w, h, fmt, filter) => {
        const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        const f = { rgb: [gl.RGB8, gl.RGB, gl.UNSIGNED_BYTE], rgba: [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE], float: [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT] }[fmt];
        gl.texImage2D(gl.TEXTURE_2D, 0, f[0], w, h, 0, f[1], f[2], null);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        return t;
      };
      let W = 0, Hh = 0, input = null, outs = [], fbs = [], frame = 0, gT = [], gF = [], tT = [], tF = [], tw = 1, th = 1, upT = null, upF = null;
      const setup = (w, h) => {
        for (const t of outs) gl.deleteTexture(t); for (const f of fbs) gl.deleteFramebuffer(f); if (input) gl.deleteTexture(input);
        W = w; Hh = h; input = tex(w, h, "rgb", gl.NEAREST); outs = []; fbs = [];
        for (let i = 0; i < 6; i++) {
          const k = i === 5 ? 3 : 1, fl = (i === 1 || i === 2) && floatFB;
          const t = tex(w * k, h * k, fl ? "float" : "rgba", i === 5 ? gl.LINEAR : gl.NEAREST);
          const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
          if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error("framebuffer " + i);
          outs.push(t); fbs.push(fb);
        }
        if (upT) { gl.deleteTexture(upT); gl.deleteFramebuffer(upF); upT = upF = null; }
        if (upP) { upT = tex(w * 3, h * 3, "rgba", gl.LINEAR); upF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, upF); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, upT, 0);
          if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { gl.deleteTexture(upT); gl.deleteFramebuffer(upF); upT = upF = null; (window.__wideLog || (window.__wideLog = [])).push("upscale: framebuffer"); } }
        for (const t of gT) gl.deleteTexture(t); for (const f of gF) gl.deleteFramebuffer(f); gT = []; gF = [];
        if (glowP) for (let i = 0; i < 2; i++) {
          const t = tex(w, h, "rgba", gl.LINEAR), fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gT.push(t); gF.push(fb);
        }
        for (const t of tT) gl.deleteTexture(t); for (const f of tF) gl.deleteFramebuffer(f); tT = []; tF = [];
        if (aT) { gl.deleteTexture(aT); gl.deleteFramebuffer(aF); aT = null; }
        if (cT) { gl.deleteTexture(cT); gl.deleteFramebuffer(cF); cT = null; }
        for (const q of pT) gl.deleteTexture(q); pT = []; if (pF) { gl.deleteFramebuffer(pF); pF = null; }
        if (preP) { pF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, pF);
          for (let i = 0; i < 3; i++) { const q = tex(w, h, "rgba", gl.LINEAR); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, q, 0); pT.push(q); }
          gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1, gl.COLOR_ATTACHMENT2]);
          if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { preP = null; (window.__wideLog || (window.__wideLog = [])).push("prelight: framebuffer"); } }
        if (gdT) { gl.deleteTexture(gdT); gl.deleteFramebuffer(gdF); gdT = null; }
        if (gdP) { gdT = tex(w, h, "rgba", gl.LINEAR); gdF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, gdF); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, gdT, 0); }
        if (shT) { gl.deleteTexture(shT); gl.deleteFramebuffer(shF); gl.deleteTexture(hmT); shT = null; }
        if (shP) { shT = tex(w, h, "rgba", gl.LINEAR); shF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, shF); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, shT, 0);
          hmT = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, hmT); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG8, w, h, 0, gl.RG, gl.UNSIGNED_BYTE, null);
          for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); }
        if (aliveP) { aT = tex(w, h, "rgba", gl.LINEAR); aF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, aF); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, aT, 0);
          cT = tex(w, h, "rgba", gl.LINEAR); cF = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, cF); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, cT, 0); }
        tw = Math.max(1, Math.ceil(w / 8)); th = Math.max(1, Math.ceil(h / 8));
        if (glowP) for (let i = 0; i < 2; i++) {
          const t = tex(tw, th, "float", gl.LINEAR), fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); tT.push(t); tF.push(fb);
        }
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      };
      // heap: bytes holding RGB888 rows of width `stride`; (sx, sy, w, h) is the part to show; dest is the
      // rectangle on the 960x720 canvas (top-left origin).
      // plain: skip the passes and show the pixels as they are (used when the phone is too slow for Sharp HD).
      return function draw(heap, off, stride, sx, sy, w, h, dest, plain) {
        if (gl.isContextLost()) return;
        if (w !== W || h !== Hh) setup(w, h);
        gl.bindVertexArray(vao); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, input);
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, stride);
        gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, sx); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, sy);
        let fxUndo = null; try { fxUndo = window.__torchFX ? window.__torchFX(heap, off, stride, sx, sy, w, h) : null; } catch (e) { fxUndo = null; }   // v257 torches (v258 sconces)
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGB, gl.UNSIGNED_BYTE, heap, off);
        if (fxUndo) fxUndo();
        gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
        frame++;
        let srcTex = input; gdOn = 0; hmPre = 0;
        if (!plain && gdP && gdT && shP && hmT && !window.__gdOff && !window.__shOff && (cur.Clean || 0) > 0.01) {
          try {
            const tg = shadowTags();
            if (tg) {
              const hy = h > 100 ? 1 - (34 + (window.__hudB || 0)) / h : 2;
              buildHm(tg[0], tg[1], heap, off, stride, sx, sy, w, h, h > 100 ? 34 + (window.__hudB || 0) : 0); hmPre = 1;
              gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, hmT); gl.bindSampler(1, null);
              gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RG, gl.UNSIGNED_BYTE, hmB);
              const du = gdP.u; gl.useProgram(gdP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, gdF); gl.viewport(0, 0, w, h);
              gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, input); gl.bindSampler(0, null); if (du.Texture) gl.uniform1i(du.Texture, 0);
              if (du.Hm) gl.uniform1i(du.Hm, 1);
              gl.uniformMatrix4fv(du.MVPMatrix, false, MVP); if (du.GPx) gl.uniform2f(du.GPx, 1 / w, 1 / h); if (du.HudY) gl.uniform1f(du.HudY, hy);
              gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gdOn = 1; srcTex = gdT;
            }
          } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("ground: " + (e && e.message || e)); window.__gdOff = 1; }
        }
        for (let i = 0; i < (plain ? 0 : 6); i++) {
          const P = passes[i], u = P.u, k = i === 5 ? 3 : 1;
          gl.useProgram(P.p); gl.bindFramebuffer(gl.FRAMEBUFFER, fbs[i]); gl.viewport(0, 0, w * k, h * k);
          gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, srcTex);
          if (u.Texture) gl.uniform1i(u.Texture, 0);
          if (u.MVPMatrix) gl.uniformMatrix4fv(u.MVPMatrix, false, MVP);
          if (u.TextureSize) gl.uniform2f(u.TextureSize, w, h);
          if (u.InputSize) gl.uniform2f(u.InputSize, w, h);
          if (u.OutputSize) gl.uniform2f(u.OutputSize, w * k, h * k);
          if (u.FrameCount) gl.uniform1i(u.FrameCount, frame);
          if (u.FrameDirection) gl.uniform1i(u.FrameDirection, 1);
          // In the preset, pass 3 reads pass 1's output (PassPrev2) and pass 5 reads pass 0's output (PassPrev5).
          const prev = i === 3 ? ["PassPrev2Texture", outs[1]] : i === 5 ? ["PassPrev5Texture", outs[0]] : null;
          if (prev && u[prev[0]]) {
            gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, prev[1]); gl.uniform1i(u[prev[0]], 1);
            const n = prev[0].replace("Texture", "");
            if (u[n + "TextureSize"]) gl.uniform2f(u[n + "TextureSize"], w, h);
            if (u[n + "InputSize"]) gl.uniform2f(u[n + "InputSize"], w, h);
          }
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          srcTex = outs[i];
        }
        let hiTex = outs[5]; if (!plain) { try { hiTex = skinPass(heap, stride, sx, sy, w, h, outs[5]); } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("skin: " + (e && e.message || e)); SKIN.on = false; } }
        gl.bindSampler(2, null);
        const lit = !plain && !!glowP;   // v198: Rich lighting always on
        const hudY = h > 100 ? 1 - (34 + (window.__hudB || 0)) / h : 2; let aliveOn = 0, preOn = 0;
        if (lit) {
          ease();
          // Glow + wide shadow map: bright pixels blurred across and down at game size, luma blur kept in alpha.
          gl.useProgram(glowP.p); const gu = glowP.u;
          for (let i = 0; i < 2; i++) {
            gl.bindFramebuffer(gl.FRAMEBUFFER, gF[i]); gl.viewport(0, 0, w, h);
            gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, i ? gT[0] : outs[0]); gl.bindSampler(0, linS);
            gl.uniform1i(gu.Texture, 0); gl.uniformMatrix4fv(gu.MVPMatrix, false, MVP); gl.uniform2f(gu.TextureSize, w, h);
            gl.uniform2f(gu.Dir, i ? 0 : 2.2, i ? 2.2 : 0); gl.uniform1i(gu.Extract, i ? 0 : 1); gl.uniform1f(gu.Thr, cur.Thr);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          }
          if (aliveP && aT && !window.__aliveOff && !(window.__gfxLow && window.__gfxLow()) && (cur.FireK > 0.01 || cur.TreeK > 0.01 || cur.ShadeK > 0.01)) {
            { const cu = canP.u; gl.useProgram(canP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, cF); gl.viewport(0, 0, w, h);   // v195: canopy once per game pixel
              gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, outs[0]); gl.bindSampler(0, linS); if (cu.Texture) gl.uniform1i(cu.Texture, 0);
              gl.uniformMatrix4fv(cu.MVPMatrix, false, MVP); if (cu.GPx) gl.uniform2f(cu.GPx, 1 / w, 1 / h);
              gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
            const au = aliveP.u; gl.useProgram(aliveP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, aF); gl.viewport(0, 0, w, h);
            gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, cT); gl.bindSampler(2, linS); if (au.Can) gl.uniform1i(au.Can, 2);
            gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, gT[1]); gl.bindSampler(1, linS); if (au.Glow) gl.uniform1i(au.Glow, 1);
            gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, outs[0]); gl.bindSampler(0, linS); if (au.Texture) gl.uniform1i(au.Texture, 0);
            gl.uniformMatrix4fv(au.MVPMatrix, false, MVP); if (au.GPx) gl.uniform2f(au.GPx, 1 / w, 1 / h); if (au.HudY) gl.uniform1f(au.HudY, hudY); if (au.SunD) gl.uniform2f(au.SunD, cur.SunDX, cur.SunDY);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindSampler(1, null); gl.bindSampler(2, null); aliveOn = 1;
          } else aliveOn = 0;
          // Light map for the moods: coloured emitters boxed down to 1/8 size, then blurred wide (about 32 game pixels).
          if (cur.Night > 0.01 || cur.TorchK > 0.01 || cur.FireK > 0.01) {
            gl.useProgram(glowP.p); if (gu.AliveOn) gl.uniform1f(gu.AliveOn, aliveOn);
            if (aliveOn) { gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, aT); gl.bindSampler(4, linS); if (gu.Alive) gl.uniform1i(gu.Alive, 4); }
            if (gu.SrcPx) gl.uniform2f(gu.SrcPx, 1 / w, 1 / h); if (gu.HudY) gl.uniform1f(gu.HudY, hudY);
            const steps = [[outs[0], 0, 0, 2], [tT[0], 1, 0, 3], [tT[1], 0, 1, 3]];
            for (let i = 0; i < 3; i++) {
              const [src, dx, dy, ex] = steps[i];
              gl.bindFramebuffer(gl.FRAMEBUFFER, tF[i & 1]); gl.viewport(0, 0, tw, th);
              gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, src); gl.bindSampler(0, linS);
              gl.uniform2f(gu.TextureSize, tw, th); gl.uniform2f(gu.Dir, dx, dy); gl.uniform1i(gu.Extract, ex); gl.uniform1f(gu.Thr, cur.LThr);
              gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
            }
          }
          shOn = 0;
          if (shP && shT && !window.__shOff && (cur.SunSh > 0.01 || cur.TorchSh > 0.01)) {
            try {
              const tg = shadowTags();
              if (tg) {
                if (!hmPre) buildHm(tg[0], tg[1], heap, off, stride, sx, sy, w, h, h > 100 ? 34 + (window.__hudB || 0) : 0);
                gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, hmT); gl.bindSampler(0, null); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
                gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RG, gl.UNSIGNED_BYTE, hmB);
                const su = shP.u; gl.useProgram(shP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, shF); gl.viewport(0, 0, w, h);
                if (su.Hm) gl.uniform1i(su.Hm, 0);
                gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tT[0]); gl.bindSampler(1, linS); if (su.Torch) gl.uniform1i(su.Torch, 1);
                gl.uniformMatrix4fv(su.MVPMatrix, false, MVP); if (su.GPx) gl.uniform2f(su.GPx, 1 / w, 1 / h); if (su.HudY) gl.uniform1f(su.HudY, hudY);
                if (su.SunD) gl.uniform2f(su.SunD, cur.SunDX, cur.SunDY);
                if (su.SunK) gl.uniform1f(su.SunK, cur.SunSh); if (su.TorchSh) gl.uniform1f(su.TorchSh, cur.TorchSh);
                if (su.TorchK) gl.uniform1f(su.TorchK, (cur.Night > 0.01 || cur.TorchK > 0.01 || cur.FireK > 0.01) ? Math.max(cur.TorchK, cur.Night) : 0);
                gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindSampler(1, null); shOn = 1;
              }
            } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("shadow: " + (e && e.message || e)); window.__shOff = 1; }
          }
          // v195: water, soft shadow edges and ground slope once per game pixel (read by LIGHT_FINAL2)
          if (preP && pF && !window.__preOff) {
            const pu = preP.u; gl.useProgram(preP.p); gl.bindFramebuffer(gl.FRAMEBUFFER, pF); gl.viewport(0, 0, w, h);
            gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, outs[0]); gl.bindSampler(0, linS); if (pu.Base) gl.uniform1i(pu.Base, 0);
            gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, shT); gl.bindSampler(1, linS); if (pu.Shad) gl.uniform1i(pu.Shad, 1);
            gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, gdT); gl.bindSampler(2, linS); if (pu.Gd) gl.uniform1i(pu.Gd, 2);
            gl.uniformMatrix4fv(pu.MVPMatrix, false, MVP); if (pu.GPx) gl.uniform2f(pu.GPx, 1 / w, 1 / h);
            if (pu.Water) gl.uniform1f(pu.Water, cur.Water); if (pu.ShOn) gl.uniform1f(pu.ShOn, shOn); if (pu.GdOn) gl.uniform1f(pu.GdOn, gdOn);
            if (pu.SunL) { const dx = cur.SunDX || 0, dy = 1 + (cur.SunDY || 0), l = Math.hypot(dx, dy) || 1; gl.uniform2f(pu.SunL, -dx / l, -dy / l); }
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.bindSampler(1, null); gl.bindSampler(2, null); preOn = 1;
          }
          gl.bindSampler(0, null);
        }
        const cw = gl.drawingBufferWidth, ch = gl.drawingBufferHeight;
        const up = !plain && !!upF && !window.__upOff;   // v235
        if (up) { gl.bindFramebuffer(gl.FRAMEBUFFER, upF); gl.viewport(0, 0, w * 3, h * 3); }
        else {
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.viewport(0, 0, cw, ch); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
        gl.viewport(dest[0], ch - dest[1] - dest[3], dest[2], dest[3]);
        }
        if (lit) {
          const FP = preOn ? fin2 : finP, fu = FP.u; gl.useProgram(FP.p);
          if (preOn) for (let i = 0; i < 3; i++) { gl.activeTexture(gl.TEXTURE7 + i); gl.bindTexture(gl.TEXTURE_2D, pT[i]); gl.bindSampler(7 + i, linS); if (fu["Pre" + i]) gl.uniform1i(fu["Pre" + i], 7 + i); }
          gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, gT[1]); gl.uniform1i(fu.Glow, 1);
          gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, hiTex); gl.uniform1i(fu.Texture, 0);
          gl.uniformMatrix4fv(fu.MVPMatrix, false, up ? MVP : MVP_FLIP);
          for (const k of ["ShadowTint", "HiTint", "GlowTint", "FogCol", "Gain", "WaterCol"]) if (fu[k]) gl.uniform3fv(fu[k], cur[k]);
          for (const k of ["Sat", "GlowK", "Clarity", "Vig", "Fog", "Lift", "Amount", "Sun", "Relief", "Water"]) if (fu[k]) gl.uniform1f(fu[k], cur[k]);
          if (fu.Time) gl.uniform1f(fu.Time, (performance.now() / 1000) % 600);
          if (fu.GPx) gl.uniform2f(fu.GPx, 1 / w, 1 / h);
          gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, outs[0]); gl.bindSampler(2, linS); if (fu.Base) gl.uniform1i(fu.Base, 2);
          if (fu.Px) gl.uniform2f(fu.Px, 1.2 / w, 1.2 / h);
          for (const k of ["NightTint", "TorchCol", "MistCol"]) if (fu[k]) gl.uniform3fv(fu[k], cur[k]);
          for (const k of ["Night", "TorchK", "Mist", "AO", "Ash", "Rain"]) if (fu[k]) gl.uniform1f(fu[k], cur[k]);
          if (fu.HudY) gl.uniform1f(fu.HudY, hudY);
          if (fu.ItemN) { const its = itemsPos(stride, h) || [], n = Math.min(16, its.length), a = new Float32Array(48);
            for (let i = 0; i < n; i++) { a[i * 3] = its[i][0] - sx; a[i * 3 + 1] = its[i][1] - sy; a[i * 3 + 2] = its[i][2]; }
            gl.uniform1i(fu.ItemN, n); if (fu['Items[0]']) gl.uniform3fv(fu['Items[0]'], a); }
          { const ap = auraPos(stride, h); auraK += ((ap ? 1 : 0) - auraK) * 0.08; if (ap) window.__auraLast = ap; const lp = ap || window.__auraLast || [0, 0];
            if (fu.AuraK) gl.uniform1f(fu.AuraK, auraK > 0.01 ? auraK : 0); if (fu.AuraB) gl.uniform1f(fu.AuraB, window.__shieldFrac || 0); if (fu.AuraW) gl.uniform1f(fu.AuraW, window.__lbGlow || 0); if (fu.AuraS) gl.uniform1f(fu.AuraS, window.__auraS || 1); if (fu.AuraX) gl.uniform1f(fu.AuraX, window.__auraX || 0); if (fu.AuraP) gl.uniform2f(fu.AuraP, (lp[0] - sx) / w, (lp[1] - sy) / h); }
          if (fu["TrapP[0]"]) { const tp = window.__trapOff ? [] : trapPos(stride, h); trapU.fill(0);
            tp.slice(0, 6).forEach((q, i) => { trapU[3 * i] = (q[0] - sx) / w; trapU[3 * i + 1] = (q[1] - sy) / h; trapU[3 * i + 2] = 1; });
            gl.uniform3fv(fu["TrapP[0]"], trapU); }
          if (fu["TrapT[0]"]) { const tg = window.__trapOff ? [] : trapGlow(stride, h); trapTU.fill(0); trapSU.fill(0); trapNU.fill(0);
            tg.slice(0, 6).forEach((q, i) => { trapTU.set([(q[0] - sx) / w, (q[1] - sy) / h, q[8] || 1, 1], 4 * i); trapSU.set([(q[2] - sx) / w, (q[3] - sy) / h, (q[4] - sx) / w, (q[5] - sy) / h], 4 * i); trapNU.set([(q[6] - sx) / w, (q[7] - sy) / h], 2 * i); });
            gl.uniform4fv(fu["TrapT[0]"], trapTU); if (fu["TrapS[0]"]) gl.uniform4fv(fu["TrapS[0]"], trapSU); if (fu["TrapN[0]"]) gl.uniform2fv(fu["TrapN[0]"], trapNU); } if (fu.Aspect) gl.uniform2f(fu.Aspect, w / h, 1);
          for (const k of ["FireK", "TreeK", "ShadeK"]) if (fu[k]) gl.uniform1f(fu[k], cur[k] || 0);
          if (fu.AliveOn) gl.uniform1f(fu.AliveOn, aliveOn); if (fu.AliveDbg) gl.uniform1f(fu.AliveDbg, window.__aliveDbg ? 1 : 0);
          gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, aT); gl.bindSampler(4, linS); if (fu.Alive) gl.uniform1i(fu.Alive, 4);
          gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, tT[0]); gl.bindSampler(3, linS); if (fu.Torch) gl.uniform1i(fu.Torch, 3);
          gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, shT); gl.bindSampler(5, linS); if (fu.Shad) gl.uniform1i(fu.Shad, 5);
          if (fu.ShOn) gl.uniform1f(fu.ShOn, shOn); if (fu.ShDbg) gl.uniform1f(fu.ShDbg, window.__shDbg && shOn ? 1 : 0);
          if (fu.Warm) gl.uniform1f(fu.Warm, cur.Warm || 0); if (fu.ShCol) gl.uniform3fv(fu.ShCol, cur.ShCol);
          gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, gdT); gl.bindSampler(6, linS); if (fu.Gd) gl.uniform1i(fu.Gd, 6);
          if (fu.GdOn) gl.uniform1f(fu.GdOn, gdOn); if (fu.GdDbg) gl.uniform1f(fu.GdDbg, window.__gdDbg && gdOn ? 1 : 0); if (fu.Clean) gl.uniform1f(fu.Clean, cur.Clean || 0);
          if (fu.SunL) { const dx = cur.SunDX || 0, dy = 1 + (cur.SunDY || 0), l = Math.hypot(dx, dy) || 1; gl.uniform2f(fu.SunL, -dx / l, -dy / l); }
        } else {
        gl.useProgram(blit.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, plain ? input : hiTex);
        gl.uniform1i(blit.u.Texture, 0); gl.uniformMatrix4fv(blit.u.MVPMatrix, false, up ? MVP : MVP_FLIP);
        }
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        if (up) {   // v235: 3x picture -> screen pixels, sharp
          for (let i = 0; i < 10; i++) gl.bindSampler(i, null);
          gl.bindFramebuffer(gl.FRAMEBUFFER, null);
          gl.viewport(0, 0, cw, ch); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
          gl.viewport(dest[0], ch - dest[1] - dest[3], dest[2], dest[3]);
          const uu = upP.u; gl.useProgram(upP.p); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, upT);
          if (uu.Texture) gl.uniform1i(uu.Texture, 0); gl.uniformMatrix4fv(uu.MVPMatrix, false, MVP_FLIP);
          if (uu.TexSize) gl.uniform2f(uu.TexSize, w * 3, h * 3); if (uu.Up) gl.uniform1f(uu.Up, dest[2] / (w * 3));
          if (uu.Sharp) gl.uniform1f(uu.Sharp, typeof window.__sharpK === "number" ? window.__sharpK : 0.35);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
      };
    } catch (e) { (window.__wideLog || (window.__wideLog = [])).push("sharp: " + (e && e.message || e)); return null; }
  }
