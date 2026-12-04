//@ module: 030-hd-backpack-jordan-2026-11-12-stop-l.js
//@ feature: HD Backpack (Jordan, 2026-11-12: "Stop limiting to gba"): see recomp/playroom/hd-backpack.py.
//@ from: v295 page lines 8517-8817
//@ iwram: 0x1FE0 0x1FE4 0x1FE5 0x1FE6 0x1FE7 0x3C00 0x3F59 0x4144 0x41B0 0x41B8 0x41BC 0x41C0 0x41C4
//@ ewram: 0x3F2A0 0x3F2A4 0x3F520 0x3F604 0x3F740 0x3F840 0x3F868 0x3F990 0x3F991 0x3FF00 0x3FF01 0x3FFE0
//@ sets: __gameText __gameTextSeq __hdBpOn __hdBpRing __padOwn
//@ reads: __goldGear __itemTier __itemTierColor __lBlip __mp __wideM
//@ elements: mpCanvas stage
  // HD Backpack (Jordan, 2026-11-12: "Stop limiting to gba"): see recomp/playroom/hd-backpack.py.
  (function hdBackpack() {
    const CNT = [18, 11, 9, 11, 10, 4, 13, 10, 24, 8, 12, 9, 8, 7, 53], START = [];
    { let s = 0; for (const c of CNT) { START.push(s); s += c; } }
    const AW = 104, AH = 80, ACOLS = 16;
    const EQ = [[7, "Amulet"], [3, "Helm"], [4, "Cloak"], [1, "Weapon"], [0, "Armor"], [2, "Shield"], [5, "Gloves"], [6, "Boots"], [20, "Orc Head"]];
    const INV = [8, 9, 10, 11, 12, 13, 14, 30, 31, 32, 33, 34];   // 30-34: the 5 cells of the stash (cell 15 shows one of them)
    const COL = { 3: "#f8e050", 9: "#6fe06f", 12: "#6fe06f", 6: "#ff6450" };
    const PGREQ = 0x3F600, HDMODE = 0x3F602, CURREQ = 0x3F603;
    const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    const str = (H8, o, n) => { let s = ""; for (let i = 0; i < n; i++) { const c = H8[o + i]; if (!c) break; s += String.fromCharCode(c); } return s; };
    const on = () => true;   // v186: always (Jordan: no old item menu)
    // v181: the game's own text lines (tools/orcslots line_wrap, EWRAM 0x0203F990): x, y, words
    const gameText = window.__gameText = (H8, ew) => {
      const b = ew + 0x3F990, n = H8[b], L = []; let o = 4;
      for (let i = 0; i < n && o < 0x170; i++) {
        const k = H8[b + o + 2]; let s = "";
        for (let j = 0; j < k; j++) { const c = H8[b + o + 3 + j]; s += c === 10 ? " " : c >= 32 && c < 127 ? String.fromCharCode(c) : ""; }
        L.push({ x: H8[b + o], y: H8[b + o + 1], s: s.trim() }); o += 3 + k;
      }
      L.sort((a, c) => a.y - c.y || a.x - c.x);
      const P = [];
      for (const l of L) {
        if (!l.s) continue;
        const q = P[P.length - 1];
        if (q && l.y - q.y1 <= 12 && Math.abs(l.x - q.x) <= 8) { q.s += (/-$/.test(q.s) ? "" : " ") + l.s; q.y1 = l.y; }
        else P.push({ x: l.x, y: l.y, y1: l.y, s: l.s });
      }
      return P;
    };
    window.__gameTextSeq = (H8, ew) => H8[ew + 0x3F991];
    const gi = (id, v) => { window.__padOwn = (window.__padOwn || 0) + 1; try { window.EJS_emulator.gameManager.simulateInput(0, id, v); } catch (e) {} window.__padOwn--; };
    const press = (id, ms = 90) => {
      if (window.__mp && window.__mp.sync) { setTimeout(() => { gi(id, 1); setTimeout(() => gi(id, 0), ms); }, 50); return; }
      gi(id, 1); setTimeout(() => gi(id, 0), ms);
    };
    let el = null, last = "", ctx = null;
    const pic = (w, big) => {
      if (w === 0xFFFFFFFF || w === 0) return "";
      const cat = w & 15, idx = (w >>> 8) & 255;
      if (cat > 14 || idx >= CNT[cat]) return "";
      const n = START[cat] + idx;
      return '<i class="hp" style="background-position:' + ((n % ACOLS) / (ACOLS - 1) * 100).toFixed(3) + "% " + (Math.floor(n / ACOLS) / 12 * 100).toFixed(3) + '%"></i>';
    };
    // v263 Backpack: the Diablo 2 tiers shared with the names on the ground (drop-labels.js)
    const tier = (w) => { if (w === 0xFFFFFFFF || !w || (w & 15) === 15) return ""; const t = window.__itemTier ? window.__itemTier(w) : "n"; return t === "n" ? "" : "t" + t; };
    const RING = 40;   // the Ring box (page only until the Three Dwarf Rings, Phase 7)
    let ringAt = -1;   // the game's cursor when the Ring box was tapped (the Ring stays picked until the cursor moves)
    window.__hdBpRing = (on) => { if (on === undefined) return ringAt >= 0; ringAt = on && ctx ? ctx.cur : -1; last = ""; return ringAt >= 0; };
    const V3CSS =
      'html body #hdBp.v3 .lp{flex:0 0 34%}' +
      'html body #hdBp.v3 .rp{display:grid;grid-template-columns:auto auto;grid-template-rows:1fr auto;align-items:center;justify-content:space-evenly;column-gap:calc(var(--c)*0.42);row-gap:calc(var(--fs)*0.4);padding:calc(var(--fs)*0.7) calc(var(--fs)*0.8) calc(var(--fs)*0.6)}' +
      'html body #hdBp.v3 .rp .bar{grid-column:1 / span 2;gap:calc(var(--fs)*0.4);margin:0}' +
      'html body #hdBp.v3 .rp .bar b{padding:calc(var(--fs)*.42) calc(var(--fs)*.7);font-size:calc(var(--fs)*.82)}' +
      'html body #hdBp.v3 .rp .bar .mid{display:flex;gap:calc(var(--fs)*0.4)}' +
      'html body #hdBp.v3 .row{gap:calc(var(--fs)*0.35)}' +
      'html body #hdBp.v3 .dl{display:grid;grid-template-columns:repeat(3,calc(var(--c)*1.08));grid-auto-rows:calc(var(--c)*0.82);gap:calc(var(--c)*0.1);grid-template-areas:"am hm ck" "wp ar sh" "rg ar gl" "oh bt ax"}' +
      'html body #hdBp.v3 .dl .cell{height:auto}' +
      'html body #hdBp.v3 .iv{grid-template-columns:repeat(4,calc(var(--c)*0.98));grid-auto-rows:calc(var(--c)*0.82);gap:calc(var(--c)*0.1)}' +
      'html body #hdBp.v3 .iv .cell,html body #hdBp.v3 .ar .cell{height:auto}' +
      'html body #hdBp.v3 .ar{grid-template-columns:repeat(2,calc(var(--c)*0.98));grid-auto-rows:calc(var(--c)*0.82);margin-top:calc(var(--c)*0.1)}' +
      'html body #hdBp.v3 .cell .hp{left:8%;right:8%;top:8%;bottom:8%}' +
      'html body #hdBp.v3 .dl .cell[data-c="0"] .hp{top:18%;bottom:18%}' +
      'html body #hdBp.v3 .cell .lb{top:50%;bottom:auto;transform:translateY(-50%);font:700 calc(var(--c)*0.15)/1.1 var(--display,Georgia,serif);letter-spacing:.06em;text-transform:uppercase;color:#a8926a;opacity:.7;padding:0 4%}' +
      'html body #hdBp.v3 .cell.tm{border-color:#5f72e6;box-shadow:inset 0 0 calc(var(--c)*0.22) rgba(95,114,230,.35),inset 0 2px 6px rgba(0,0,0,.6)}' +
      'html body #hdBp.v3 .cell.tr{border-color:#d9c548;box-shadow:inset 0 0 calc(var(--c)*0.22) rgba(217,197,72,.32),inset 0 2px 6px rgba(0,0,0,.6)}' +
      'html body #hdBp.v3 .cell.tu{border-color:#c49a4e;box-shadow:inset 0 0 calc(var(--c)*0.26) rgba(214,170,90,.4),inset 0 2px 6px rgba(0,0,0,.6)}' +
      'html body #hdBp.v3 .cell.ts{border-color:#46b85c;box-shadow:inset 0 0 calc(var(--c)*0.22) rgba(70,184,92,.35),inset 0 2px 6px rgba(0,0,0,.6)}' +
      'html body #hdBp.v3 .cell.rw::after{background:rgba(190,24,12,0.26);box-shadow:inset 0 0 0 2px rgba(255,80,60,0.85)}' +
      'html body #hdBp.v3 .cell.gb{border-color:#ffc21a;box-shadow:0 0 0 1px #ffc21a,0 0 calc(var(--c)*0.22) rgba(255,190,30,0.8),inset 0 2px 6px rgba(0,0,0,0.55)}' +
      'html body #hdBp.v3 .cell.cur{border-color:#ffe08a;box-shadow:0 0 0 2px #f6c45a,0 0 calc(var(--c)*.35) rgba(255,190,80,.9),inset 0 0 calc(var(--c)*.25) rgba(255,200,110,.25)}' +
      'html body #hdBp.v3 .cell.rg.e .lb::before{content:"";display:block;margin:0 auto calc(var(--c)*0.06);width:calc(var(--c)*0.3);height:calc(var(--c)*0.3);border-radius:50%;border:calc(var(--c)*0.045) solid rgba(201,154,70,.55);box-shadow:0 0 calc(var(--c)*0.12) rgba(255,200,110,.25)}' +
      'html body #hdBp.v3 .cell.hid{visibility:hidden}' +
      'html body #hdBp.v3 .nm{overflow-wrap:anywhere}' +
      'html body #hdBp.v3 .tr3{font:700 calc(var(--fs)*0.75)/1 var(--display,Georgia,serif);letter-spacing:.12em;text-transform:uppercase}' +
      // phone held upright: the whole screen, details on top, then the doll and the backpack side by side or stacked
      'html body #hdBp.v3.up{padding:calc(env(safe-area-inset-top,0px) + var(--fs)*0.6) calc(env(safe-area-inset-right,0px) + var(--fs)*0.7) calc(env(safe-area-inset-bottom,0px) + var(--fs)*0.6) calc(env(safe-area-inset-left,0px) + var(--fs)*0.7);flex-direction:column;gap:calc(var(--fs)*0.9)}' +
      'html body #hdBp.v3.up .lp{flex:1 1 auto;min-height:calc(var(--fs)*9);padding:calc(var(--fs)*0.9) calc(var(--fs)*1)}' +
      'html body #hdBp.v3.up .lp .big{width:calc(var(--fs)*4.6);height:calc(var(--fs)*3.5);align-self:flex-start;float:none}' +
      'html body #hdBp.v3.up .rp{flex:0 0 auto;grid-template-columns:auto;grid-template-rows:auto auto auto;row-gap:calc(var(--fs)*0.8);padding-top:calc(var(--fs)*1)}' +
      'html body #hdBp.v3.up .rp .bar{grid-column:1}' +
      'html body #hdBp.v3.wd{box-sizing:border-box;padding-left:max(env(safe-area-inset-left,0px),calc(var(--fs)*0.6));padding-right:max(env(safe-area-inset-right,0px),calc(var(--fs)*0.6))}' +
      'html body #hdBp.v3.up .dl{grid-template-columns:repeat(3,calc(var(--c)*1.2))}';
    let cssOn = false;
    const addV3Css = () => { if (cssOn) return; cssOn = true; const st = document.createElement("style"); st.id = "hdBpV3Css"; st.textContent = V3CSS; document.head.appendChild(st); };
    function build() {
      el = document.createElement("div"); el.id = "hdBp"; el.hidden = true;
      el.innerHTML = '<style>' +
        '#hdBp{position:fixed;z-index:23;box-sizing:border-box;display:flex;gap:2.2%;padding:2.2% 2.6% 1.6%;color:#f3ead6;font:600 var(--fs,14px)/1.3 var(--ui,system-ui,sans-serif);' +
        'background:radial-gradient(120% 90% at 30% 0%,#2a2118 0%,#15110c 60%,#0b0907 100%);-webkit-user-select:none;user-select:none;touch-action:none}' +
        '#hdBp[hidden]{display:none}' +
        '#hdBp .pg{position:relative;border:2px solid rgba(216,178,90,0.55);border-radius:calc(var(--fs)*0.8);background:rgba(10,8,6,0.55);box-shadow:inset 0 0 calc(var(--fs)*2) rgba(0,0,0,0.6)}' +
        '#hdBp .lp{flex:0 0 40%;padding:calc(var(--fs)*1.1);overflow-y:auto;display:flex;flex-direction:column;gap:calc(var(--fs)*0.35)}' +
        '#hdBp .rp{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:space-evenly;padding:calc(var(--fs)*0.6) calc(var(--fs)*0.8)}' +
        '#hdBp .hdr{font:700 calc(var(--fs)*0.8)/1 var(--display,Georgia,serif);letter-spacing:.14em;text-transform:uppercase;color:#d8b25a;opacity:.85;align-self:flex-start}' +
        '#hdBp .gr{display:grid;gap:calc(var(--c)*0.12)}' +
        '#hdBp .eq{grid-template-columns:repeat(3,calc(var(--c)*1.28))}' +
        '#hdBp .iv{grid-template-columns:repeat(4,var(--c))}' +
        '#hdBp .ar{grid-template-columns:repeat(2,var(--c))}' +
        '#hdBp .cell{position:relative;height:calc(var(--c)*0.82);border-radius:calc(var(--c)*0.12);background:linear-gradient(180deg,#3a3128,#231d17);border:2px solid #5a4a34;box-shadow:inset 0 2px 6px rgba(0,0,0,0.6);cursor:pointer;overflow:hidden}' +
        '#hdBp .cell.m{border-color:#3f9a46}#hdBp .cell.u{border-color:#b8433a}' +
        '#hdBp .cell.oh{background:linear-gradient(180deg,#3a2622,#22160f)}' +
        '#hdBp .cell.ax{background:linear-gradient(180deg,#25303c,#161d26);border-color:#3c5a78}' +
        '#hdBp .cell.gb{border-color:#ffc21a;box-shadow:0 0 0 1px #ffc21a,0 0 calc(var(--c)*0.22) rgba(255,190,30,0.8),inset 0 2px 6px rgba(0,0,0,0.55)}' +
        '#hdBp .cell .gu{position:absolute;left:6%;top:3%;z-index:2;font-size:calc(var(--c)*0.2);line-height:1;color:#ffd23a;text-shadow:0 1px 2px #000,0 0 4px rgba(255,190,30,0.9);pointer-events:none}' +
        '#hdBp .cell.rw::after{content:"";position:absolute;inset:0;z-index:1;border-radius:inherit;background:rgba(200,20,10,0.45);box-shadow:inset 0 0 0 2px rgba(255,70,50,0.9);pointer-events:none}' +
        '#hdBp .cell.cur{border-color:#f6dc94;box-shadow:0 0 0 2px #f6dc94,0 0 calc(var(--c)*0.3) rgba(255,200,100,0.8),inset 0 2px 6px rgba(0,0,0,0.5)}' +
        '#hdBp .cell.mv{outline:2px dashed #7cc8e8;outline-offset:-5px}' +
        '#hdBp .cell .hp{position:absolute;left:6%;right:6%;top:4%;bottom:14%;background-image:url(wide/items.png);background-size:1600% 1300%;background-repeat:no-repeat;image-rendering:auto}' +
        '#hdBp .cell .lb{position:absolute;left:0;right:0;bottom:2%;text-align:center;font-size:calc(var(--c)*0.15);line-height:1;color:#c9b88f;opacity:.75;pointer-events:none}' +
        '#hdBp .cell .ct{position:absolute;right:6%;top:4%;font-size:calc(var(--c)*0.19);color:#fff;text-shadow:0 1px 2px #000}' +
        '#hdBp .big{width:calc(var(--fs)*6.2);height:calc(var(--fs)*4.8);flex:none;align-self:center;position:relative}' +
        '#hdBp .lp.mn .big{width:calc(var(--fs)*4.2);height:calc(var(--fs)*3.2)}' +
        '#hdBp .big .hp{position:absolute;inset:0;background-image:url(wide/items.png);background-size:1600% 1300%;background-repeat:no-repeat}' +
        '#hdBp .nm{font:700 calc(var(--fs)*1.3)/1.15 var(--display,Georgia,serif)}' +
        '#hdBp .wh{font-size:calc(var(--fs)*0.85);opacity:.65}' +
        '#hdBp .acts{display:flex;flex-direction:column;gap:calc(var(--fs)*0.3);margin-top:calc(var(--fs)*0.3)}' +
        '#hdBp .acts b{font-weight:600;padding:calc(var(--fs)*0.35) calc(var(--fs)*0.8);border-radius:calc(var(--fs)*0.5);border:1px solid rgba(216,178,90,0.5);color:#d9cfb8;cursor:pointer}' +
        '#hdBp .acts b.sel{background:#d8b25a;color:#1a1208;border-color:#f6dc94}' +
        '#hdBp .q{opacity:.85;margin-top:calc(var(--fs)*0.4)}' +
        '#hdBp .tip{margin-top:auto;font-size:calc(var(--fs)*0.8);opacity:.55}' +
        '#hdBp .bar{display:flex;justify-content:space-between;width:100%;margin-top:calc(var(--fs)*0.3)}' +
        '#hdBp .bar b{font:700 calc(var(--fs)*0.85)/1 var(--display,Georgia,serif);letter-spacing:.06em;padding:calc(var(--fs)*0.45) calc(var(--fs)*1);border-radius:999px;border:2px solid #d8b25a;background:rgba(14,11,8,0.85);cursor:pointer}' +
        '#hdBp .row{display:flex;flex-direction:column;align-items:center;gap:calc(var(--fs)*0.25)}' +
        '#hdBp .rn{display:flex;gap:calc(var(--fs)*0.35);flex-wrap:wrap;margin-top:calc(var(--fs)*0.3)}' +
        '#hdBp .rn b{min-width:calc(var(--fs)*2.2);text-align:center;font:700 calc(var(--fs)*1)/1 var(--display,Georgia,serif);padding:calc(var(--fs)*0.5) calc(var(--fs)*0.4);border-radius:calc(var(--fs)*0.5);border:2px solid #5a4a34;background:linear-gradient(180deg,#3a3128,#231d17);color:#d9cfb8;cursor:pointer}' +
        '#hdBp .rn b.sel{border-color:#f6dc94;box-shadow:0 0 0 2px #f6dc94,0 0 calc(var(--fs)*0.8) rgba(255,200,100,0.8);color:#fff}' +
        '</style><div class="pg lp"></div><div class="pg rp"></div>';
      document.body.appendChild(el);
      el.addEventListener("pointerdown", (e) => {
        e.preventDefault();
        if (!ctx) return;
        const t = e.target.closest("[data-c],[data-o],[data-k],[data-r]");
        if (!t) return;
        const { H8, ew, iw, cur, sub } = ctx;
        if (t.dataset.r !== undefined) {   // v186: a rune box: walk the game's rune cursor there (Left/Right), a tap on the picked one = A
          const want = +t.dataset.r; let n = 0;
          const step = () => {
            const u = (H8[iw + 0x1FE7] === 2 || H8[iw + 0x1FE7] === 3) ? ((H8[iw + 0x1FE4] | H8[iw + 0x1FE5] << 8 | H8[iw + 0x1FE6] << 16) >>> 0) : -1;
            if (u < 0 || H8[iw + 0x41C0] !== 4) return;
            const s = H8[iw + 0x1FE7] === 2 ? H8[ew + (u & 0x3ffff) + 0x62] : H8[iw + (u & 0x7fff) + 0x62];
            if (s === want) { if (n === 0) press(8); return; }
            if (++n > 6) return;
            press(want > s ? 7 : 6, 70); setTimeout(step, 260);
          };
          step();
          return;
        }
        if (t.dataset.k) { const k = t.dataset.k; if (k === "L" && window.__lBlip) window.__lBlip(); else press(k === "L" ? 10 : k === "R" ? 11 : k === "A" ? 8 : 0); return; }
        if (t.dataset.o !== undefined) {           // a menu row: move the game's menu to it, then A
          const want = +t.dataset.o, list = ctx.menu ? ctx.menu.o.map((x) => x[0]) : [], at = list.indexOf(ctx.menu ? ctx.menu.sel : -1), to = list.indexOf(want);
          if (to < 0) return;
          const selAt = ctx.sub === 3 ? 0x41C4 : 0x41BC; let n = 0;
          const step = () => {
            const s = H8[iw + selAt], i = list.indexOf(s);
            if (s === want) { press(8); return; }
            if (++n > 12 || H8[iw + 0x41C0] !== ctx.sub) return;
            press(i < 0 || i < to ? 5 : 4, 70); setTimeout(step, 260);
          };
          step();
          return;
        }
        let c = +t.dataset.c;
        if (c === RING) { if (sub === 0) { ringAt = cur; last = ""; } return; }   // v263: the Ring box (page only)
        if (sub === 0) {
          if (c === ctx.vcur) press(8);
          else { H8[ew + CURREQ] = c + 1; press(5); }
        } else if (sub === 6 && c >= 30 && c < 35 && c !== 30 + ctx.win) {   // v181: Move Item onto a stash box (1-player)
          if (c !== ctx.vcur) H8[ew + 0x3F604] = c - 30 + 1;
        } else if (sub === 6 && ((c >= 8 && c < 15) || c === 30 + ctx.win)) {   // Move Item: walk the game's target cursor there, then A
          if (c >= 30) c = 15;
          const from = ctx.tg >= 8 && ctx.tg < 16 ? ctx.tg : cur;
          let x = (from & 3), y = (from >> 2) & 1; const tx = c & 3, ty = (c >> 2) & 1, seq = [];
          while (x < tx) { seq.push(7); x++; } while (x > tx) { seq.push(6); x--; } while (y < ty) { seq.push(5); y++; } while (y > ty) { seq.push(4); y--; }
          seq.push(8);
          const go = () => { const k = seq.shift(); if (k === undefined) return; press(k, 70); setTimeout(go, 150); };
          go();
        }
      });
    }
    setInterval(() => {
      try {
        const M = window.__wideM;
        const hide = () => { window.__hdBpOn = false; if (el && !el.hidden) { el.hidden = true; last = ""; } };
        if (!M || !M.HEAPU8 || !M._rotk_iwram || (M._rotk_link_iwram && (!M._rotk_link_on() || (window.__mp && window.__mp.online && !window.__mp.sync)))) return hide();   // v179: local P2 games too; v180: online too
        const onl = !!(window.__mp && window.__mp.online), me = onl ? window.__mp.me & 1 : 0;
        const iw = onl ? M._rotk_link_iwram(me) : M._rotk_iwram(), ew = onl ? M._rotk_link_ewram(me) : M._rotk_ewram();
        if (!iw || !ew) return hide();
        const H8 = M.HEAPU8, r32 = (o) => (H8[o] | H8[o + 1] << 8 | H8[o + 2] << 16 | H8[o + 3] << 24) >>> 0;
        const state = H8[iw + 0x41B0], sub = H8[iw + 0x41C0];
        const want = on() && state === 10;
        H8[ew + HDMODE] = want ? 1 : 0;
        if (!want) return hide();   // v186: every substate (v181: 8 = a message; 4 = Carve Rune; others = the game's words + OK/Back)
        const ui = r32(iw + 0x1FE0), cur = ui >>> 24 === 2 ? H8[ew + (ui & 0x3ffff) + 0x62] : ui >>> 24 === 3 ? H8[iw + (ui & 0x7fff) + 0x62] : 255;
        const cv = document.getElementById("mpCanvas"); if (!cv) return hide();
        const r = cv.getBoundingClientRect(); if (!r.width) return hide();
        if (!el) build();
        const p = H8[iw + 0x3F59] & 1, hero = iw + 0x3C00 + 0x1AC * p, hid = H8[hero + 0x19F];
        const inv = []; for (let i = 0; i < 16; i++) inv.push(r32(hero + 0x3C + 4 * i));
        const nOrc = Math.min(4, H8[ew + 0x3FFE0 + p]), orc = [];
        for (let i = 0; i < 4; i++) orc.push(i < nOrc ? (((H8[ew + 0x3FF00 + 8 * p + 2 * i] | H8[ew + 0x3FF01 + 8 * p + 2 * i] << 8) << 16) | 0x17FE) >>> 0 : 0xFFFFFFFF);
        const nas = hid === 1 ? 2 : hid === 0 ? 1 : 0, aw = [r32(ew + 0x3F2A0 + 8 * p), r32(ew + 0x3F2A4 + 8 * p)];
        const win = Math.min(4, H8[ew + 0x3F868 + p]), stash = []; for (let i = 0; i < 5; i++) stash.push(r32(ew + 0x3F840 + 20 * p + 4 * i));
        const wordOf = (c) => c > 34 ? 0xFFFFFFFF : c >= 30 ? (c - 30 === win ? inv[15] : stash[c - 30]) : c < 16 ? inv[c] : c < 24 ? orc[c - 20] : (aw[c - 24] & 15) === 7 ? aw[c - 24] : 0xFFFFFFFF;
        const vcur = cur === 15 ? 30 + win : cur;
        const ui2 = r32(iw + 0x1FE4), tg = sub !== 6 && sub !== 4 ? 255 : ui2 >>> 24 === 2 ? H8[ew + (ui2 & 0x3ffff) + 0x62] : ui2 >>> 24 === 3 ? H8[iw + (ui2 & 0x7fff) + 0x62] : 255;
        const vtg = sub === 4 ? 255 : tg === 15 ? 30 + win : tg;   // v181: Move Item's target box (v186: sub 4 = rune cursor)
        const other = !(sub <= 4 || sub === 6 || sub === 8);
        const words = sub === 4 || other ? gameText(H8, ew).filter((q) => q.x >= 112).map((q) => q.s).join(" ") : "";
        const msg = sub === 8 ? gameText(H8, ew).filter((q) => q.x >= 112 && q.y >= 64).map((q) => q.s).join(" ") : "";
        // the game's item menu (same reading as the item panel): base 0x030041B0, +8 Carve Rune, +0xC option, +0x14 Yes/No
        let menu = null;
        if (sub === 1) {
          const o = [[0, cur < 8 || cur >= 20 ? "Unequip" : "Equip"], [1, "Discard"]];
          if (cur >= 8 && cur < 16 && r32(iw + 0x41B8)) o.push([2, "Carve Rune"]);
          if (cur >= 8 && cur < 16) o.push([3, "Move Item"]);
          if (r32(iw + 0x4144) & 0x20) o.push([4, "Trade"]);
          menu = { q: "What would you like to do with this item?", o, sel: H8[iw + 0x41BC] };
        } else if (sub === 3) menu = { q: "Are you sure you want to discard this item?", o: [[0, "Yes"], [1, "No"]], sel: H8[iw + 0x41C4] };
        ctx = { H8, ew, iw, cur, vcur, win, sub, menu, tg, vtg };
        if (cur === 255) last = "";
        // v263: sideways the page sits exactly over the game picture; upright it takes the whole screen
        const stg = document.getElementById("stage"), sr = stg ? stg.getBoundingClientRect() : null;
        const up = innerHeight > innerWidth * 1.05 && sr && sr.width > 0;
        // sideways with the touch pad showing, the game picture is only the middle of the screen: cover the pad too (the bar has B and A)
        const wide = !up && sr && sr.width > r.width * 1.15;
        const B = (up || wide) ? { left: sr.left, top: sr.top, width: sr.width, height: sr.height } : { left: r.left, top: r.top, width: r.width, height: r.height };
        const fs = up ? Math.max(10, Math.min(15, Math.round(B.width * 0.034))) : Math.max(9, Math.round(B.height * 0.03));
        const c = up ? Math.max(34, Math.min((B.width - fs * 4) / 4.4, B.height * 0.074)) : Math.max(30, Math.min((B.height * 0.9 - fs * 5.2) / 3.75, (B.width * 0.64 - fs * 3) / 8.8));
        if (ringAt >= 0 && ringAt !== cur) ringAt = -1;
        const ringOn = ringAt >= 0 && sub === 0;
        const P = ew + 0x3F520, Q = ew + 0x3F740, has = H8[P + 10] === cur && r32(P);
        const worn = cur >= 8 && cur < 16 ? r32(Q + 4) : 0, wtext = worn ? str(H8, Q + 8, 200) : "";
        const key = [B.left, B.top, B.width, B.height, up, wide, ringOn, cur, sub, inv.join(), orc.join(), aw.join(), stash.join(), win, has ? r32(P) : 0, worn, wtext, menu ? menu.sel + ":" + menu.o.length : "", vtg, msg, tg, words].join("/");
        window.__hdBpOn = true;
        if (key === last && !el.hidden) return;
        last = key;
        addV3Css(); el.classList.add("v3"); el.classList.toggle("up", !!up); el.classList.toggle("wd", !!wide);
        el.style.left = B.left + "px"; el.style.top = B.top + "px"; el.style.width = B.width + "px"; el.style.height = B.height + "px";
        el.style.setProperty("--fs", fs + "px"); el.style.setProperty("--c", Math.round(c) + "px");
        // left page
        let L = "";
        const w = wordOf(vcur);
        if (ringOn) {
          L += '<div class="nm" style="color:#d9b25e">Ring slot</div><div class="wh">Empty</div>' +
            '<div style="margin-top:calc(var(--fs)*0.4);opacity:.85">Kept for the Three Dwarf Rings: Thr&oacute;r\'s Ring, the Firebeard Ring and the Blacklock Ring, the rarest finds in Middle-earth. They come with Phase 7.</div>';
        } else if (has && w && (w & 15) !== 15) {
          const name = str(H8, P + 12, 44), text = str(H8, P + 0x38, 168), lv = H8[P + 9], low = H8[P + 11], col = H8[P + 8];
          const lines = text.replace(/\s*\(page 2 of your backpack[^)]*\)/, "").replace(/in an Orc Head slot/, "in the Orc Head slot").split(/, |\. (?=[A-Z])/).map((s) => s.trim()).filter(Boolean);
          L += '<div class="big">' + pic(w) + "</div>" +
            '<div class="nm" style="color:' + (window.__itemTierColor ? window.__itemTierColor(w) : COL[col] || "#f3ead6") + '">' + esc(name) + "</div>" +
            (tier(w) ? '<div class="tr3" style="color:' + window.__itemTierColor(w) + '">' + { tm: "Magic", tr: "Rare", tu: "Unique", ts: "Set" }[tier(w)] + "</div>" : "") +
            '<div class="wh">' + (cur < 8 || cur === 20 ? "Wearing" : cur >= 24 ? "Arrow slot" : "Backpack") + "</div>" +
            (lv ? '<div style="color:' + (low ? "#ff6450" : "#6fe06f") + '">Min. Level: ' + lv + "</div>" : "") +
            "<div>" + cmpLines(lines, wtext, fs) + "</div>";
        } else {
          const nm = (EQ.find((x) => x[0] === cur) || [0, cur >= 24 ? "Arrow" : cur >= 20 ? "Orc Head" : "Backpack"])[1];
          L += '<div class="nm" style="color:#c9b88f">' + esc(nm) + " slot</div><div class=\"wh\">Empty</div>";
        }
        if (menu) {
          L += '<div class="q">' + esc(menu.q) + '</div><div class="acts">' + menu.o.map(([id, s]) => '<b data-o="' + id + '"' + (id === menu.sel ? ' class="sel"' : "") + ">" + esc(s) + "</b>").join("") + "</div>";
        } else if (sub === 4) {   // v186: Carve Rune, the game's rune cursor (0-3 runes, 4 = back)
          L += '<div class="q" style="color:#d8b25a">Carve Rune: pick a rune</div><div class="rn">' +
            ["I", "II", "III", "IV", "Back"].map((s, i) => '<b data-r="' + i + '"' + (i === tg ? ' class="sel"' : "") + ">" + s + "</b>").join("") + "</div>" +
            (words ? '<div class="q">' + esc(words) + "</div>" : "") + '<div class="acts"><b class="sel" data-k="A">' + (tg === 4 ? "Back" : "Carve") + '</b><b data-k="B">Cancel</b></div>';
        } else if (other) {   // v186: anything else the game asks: its own words, OK / Back
          L += (words ? '<div class="q" style="color:#f8e050">' + esc(words) + "</div>" : "") + '<div class="acts"><b class="sel" data-k="A">OK</b><b data-k="B">Back</b></div>';
        } else if (sub === 6) L += '<div class="q" style="color:#7cc8e8">Move Item: pick the backpack box to move it to.</div>';
        else if (sub === 8) {   // v181: the game's message (level too low, backpack full...), its own words
          let m = msg;
          if (!m) m = has && H8[P + 11] ? "You are not high enough level to equip this item!" : cur < 8 || cur >= 20 ? "Your backpack is full!" : "This hero cannot use this item.";
          L += '<div class="q" style="color:#f8e050;font-size:calc(var(--fs)*1.1)">' + esc(m) + '</div><div class="acts"><b class="sel" data-k="A">OK</b></div>';
        }
        L += '<div class="tip">' + (sub === 0 ? "A or tap again: actions &middot; B: close" : sub === 4 ? "&#9666; &#9656; pick &middot; A: carve &middot; B: back" : sub === 6 ? "Tap a box or move with the d-pad &middot; A: put it there &middot; B: cancel" : sub === 8 ? "A or B: OK" : "B: back") + "</div>";
        el.children[1].innerHTML = L; el.children[1].classList.toggle("mn", !!menu || sub === 4);
        // right page
        const cell = (cc, label, cls) => {
          const ww = wordOf(cc), ar = cc >= 24 && (ww & 15) === 7;
          let gb = ((cc >= 8 && cc < 16) || cc >= 30) && window.__goldGear && window.__goldGear(ww, inv.slice(0, 8), hid);
          const rw = window.__goldGear && window.__goldGear.cant && window.__goldGear.cant(ww, hid, H8[hero + 0x19C] + 1);
          if (rw) gb = false;   // red wins: it can't go on yet
          return '<div class="cell ' + (cls || "") + " " + tier(ww) + (gb ? " gb" : "") + (rw ? " rw" : "") + (ctx.sub === 6 ? (cc === ctx.vtg ? " cur" : "") + (cc === vcur ? " mv" : "") : cc === vcur && !ringOn ? " cur" : "") + '" data-c="' + cc + '">' + pic(ww) + (gb ? '<span class="gu">&#9650;</span>' : "") +
            (ar ? '<span class="ct">' + ((ww >>> 16) & 255) + "</span>" : "") + (label && (ww === 0xFFFFFFFF || !ww || (ww & 15) === 15) ? '<span class="lb">' + label + "</span>" : "") + "</div>";
        };
        const AREA = { 7: "am", 3: "hm", 4: "ck", 1: "wp", 0: "ar", 2: "sh", 5: "gl", 6: "bt", 20: "oh" };
        const at = (h, a) => h.replace('<div class="cell ', '<div style="grid-area:' + a + '" class="cell ');
        let R = '<div class="row"><div class="hdr">Equipped</div><div class="dl">' +
          EQ.map(([cc, lb]) => at(cell(cc, lb === "Shield" && (wordOf(2) & 15) === 7 ? "Arrows" : lb, cc === 20 ? "oh" : ""), AREA[cc])).join("") +
          at(cell(RING, "Ring", "rg e" + (ringOn ? " cur" : "")), "rg") +
          (nas ? at(cell(24, "Arrows", "ax"), "ax") : '<div class="cell hid" style="grid-area:ax"></div>') + "</div></div>";
        R += '<div class="row"><div class="hdr">Backpack</div><div class="gr iv">' +
          INV.map((cc) => cell(cc, "", "")).join("") + "</div>" +
          (nas > 1 ? '<div class="gr ar">' + cell(25, "Arrows", "ax") + "</div>" : "") + "</div>";
        R += '<div class="bar"><b data-k="L">&#9666; L&nbsp; Stats</b><span class="mid"><b data-k="B">B&nbsp; Close</b><b data-k="A">A&nbsp; ' + (sub === 0 ? "Use" : "OK") + '</b></span><b data-k="R">Skills &nbsp;R &#9656;</b></div>';
        el.children[2].innerHTML = R;
        el.hidden = false;
      } catch (e) { if (el) el.hidden = true; window.__hdBpOn = false; }
    }, 80);
  })();


