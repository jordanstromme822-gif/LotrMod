//@ module: 033-function-itempanel.js
//@ feature: Frodo and Legolas (Jordan, 2026-11-10): their arrow slots push the game's text under the slots into 3 scrolling
//@ from: v293 page lines 9500-9561
//@ iwram: 0x1FE0 0x3C00 0x3F59 0x4144 0x41B0 0x41B8 0x41BC 0x41C0 0x41C4
//@ ewram: 0x3F520 0x3F740
//@ reads: __hdBpOn __mp __wideM
//@ elements: mpCanvas
  (function itemPanel() {
    let el = null, shown = "";
    const COL = { 3: "#f8e050", 9: "#6fe06f", 12: "#6fe06f", 6: "#ff6450" };
    const WHERE = (c) => (c < 8 ? "Wearing" : c < 16 ? "Backpack" : c < 24 ? "Orc Head slot" : "Arrow slot");
    const str = (H8, o, n) => { let t = ""; for (let i = 0; i < n; i++) { const c = H8[o + i]; if (!c) break; t += String.fromCharCode(c); } return t; };
    const esc = (t) => t.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
    const hide = () => { if (el && !el.hidden) { el.hidden = true; shown = ""; } };
    setInterval(() => {
      try {
        const M = window.__wideM;
        if (!M || !M.HEAPU8 || window.__hdBpOn) return hide();
        const me = (window.__mp && window.__mp.me) || 0;
        const iw = M._rotk_link_iwram ? M._rotk_link_iwram(me) : M._rotk_iwram();
        const ew = M._rotk_link_ewram ? M._rotk_link_ewram(me) : M._rotk_ewram();
        if (!iw || !ew) return hide();
        const H8 = M.HEAPU8, r32 = (o) => (H8[o] | H8[o + 1] << 8 | H8[o + 2] << 16 | H8[o + 3] << 24) >>> 0;
        const state = r32(iw + 0x41B0) & 255, sub = H8[iw + 0x41C0];
        const ui = r32(iw + 0x1FE0), cur = ui >>> 24 === 2 ? H8[ew + (ui & 0x3ffff) + 0x62] : ui >>> 24 === 3 ? H8[iw + (ui & 0x7fff) + 0x62] : 255;
        const P = ew + 0x3F520;
        // Frodo and Legolas (Jordan, 2026-11-10): their arrow slots push the game's text under the slots into 3 scrolling
        // lines, so the item menu (Equip / Discard / ...) and the "Are you sure?" question show in this panel too.
        const lp = H8[iw + 0x3F59] & 1, hid = H8[iw + 0x3C00 + 0x1AC * lp + 0x19F], leg = hid >= 0;   // Backpack step 1 (Jordan, 2026-11-12): the item menu shows in the panel for every hero   // v169: page 2 gives 1-player games the whole text back
        if (state !== 10 || (sub !== 0 && sub !== 1 && sub !== 2 && !(leg && sub === 3)) || cur >= 16 && cur < 20 || H8[P + 10] !== cur || !r32(P)) return hide();
        let menu = null;   // the game's item menu: base 0x030041B0, +8 Carve Rune shown, +0xC option, +0x14 Yes/No
        if (leg && sub === 1) {
          const o = [[0, cur < 8 || cur >= 20 ? "Unequip" : "Equip"], [1, "Discard"]];
          if (r32(iw + 0x41B8)) o.push([2, "Carve Rune"]);
          if (cur >= 8 && cur < 16) o.push([3, "Move Item"]);
          if (r32(iw + 0x4144) & 0x20) o.push([4, "Trade"]);
          menu = { q: "What would you like to do with this item?", o, sel: H8[iw + 0x41BC] };
        } else if (leg && sub === 3) menu = { q: "Are you sure you want to discard this item?", o: [[0, "Yes"], [1, "No"]], sel: H8[iw + 0x41C4] };
        const name = str(H8, P + 12, 44), text = str(H8, P + 0x38, 168), lv = H8[P + 9], low = H8[P + 11], col = H8[P + 8];
        // Compare (Backpack step 1): the worn item in the same slot, text at EWRAM 0x0203F740 (orcslots.c panel_worn())
        const Q = ew + 0x3F740, worn = cur >= 8 && cur < 16 ? r32(Q + 4) : 0, wtext = worn ? str(H8, Q + 8, 200) : "";
        const right = cur < 8, key = [r32(P), right, worn, wtext, menu ? sub + ":" + menu.sel + ":" + menu.o.map((x) => x[0]).join("") : ""].join("/");
        const cv = document.getElementById("mpCanvas"); if (!cv) return hide();
        const r = cv.getBoundingClientRect(); if (!r.width) return hide();
        if (!el) { el = document.createElement("div"); el.id = "itemPanel"; el.hidden = true; document.body.appendChild(el); }
        const fs = Math.max(10, Math.round(r.height * 0.036));
        el.style.cssText = "position:fixed;z-index:27;pointer-events:none;box-sizing:border-box;overflow:hidden;" +
          "left:" + (r.left + r.width * (right ? 0.515 : 0.012)) + "px;top:" + (r.top + r.height * 0.1) + "px;width:" + (r.width * 0.473) + "px;max-height:" + (r.height * 0.78) + "px;" +
          "padding:" + Math.round(fs * 0.8) + "px " + Math.round(fs * 0.95) + "px;border-radius:" + Math.round(fs * 0.7) + "px;border:2px solid #d8b25a;background:rgba(8,6,4,0.93);" +
          "box-shadow:0 4px 18px rgba(0,0,0,0.6);color:#f3ead6;font:600 " + fs + "px/1.3 var(--ui, system-ui, sans-serif);";
        if (key === shown && !el.hidden) return;
        shown = key;
        const lines = text.split(/, |\. (?=[A-Z])/).map((t) => t.trim()).filter(Boolean);
        const mh = menu ? '<div style="margin-bottom:' + Math.round(fs * 0.6) + 'px;padding-bottom:' + Math.round(fs * 0.6) + 'px;border-bottom:1px solid rgba(216,178,90,0.45)">' +
          '<div style="margin-bottom:' + Math.round(fs * 0.4) + 'px">' + esc(menu.q) + "</div>" +
          '<div style="display:flex;flex-wrap:wrap;gap:' + Math.round(fs * 0.4) + 'px">' + menu.o.map(([id, t]) => {
            const on = id === menu.sel;
            return '<span style="padding:' + Math.round(fs * 0.25) + "px " + Math.round(fs * 0.7) + "px;border-radius:" + Math.round(fs * 0.5) + "px;" +
              (on ? "background:#d8b25a;color:#1a1208;border:1px solid #f6dc94;font-weight:700" : "border:1px solid rgba(216,178,90,0.5);color:#d9cfb8") + '">' + esc(t) + "</span>";
          }).join("") + "</div></div>" : "";
        el.innerHTML = mh + '<div style="font:700 ' + Math.round(fs * 1.15) + 'px/1.15 var(--display, Georgia, serif);color:' + (COL[col] || "#f3ead6") + ';margin-bottom:' + Math.round(fs * 0.3) + 'px">' + esc(name) + "</div>" +
          '<div style="font-size:' + Math.round(fs * 0.85) + 'px;opacity:0.7;margin-bottom:' + Math.round(fs * 0.35) + 'px">' + WHERE(cur) + "</div>" +
          (lv ? '<div style="color:' + (low ? "#ff6450" : "#6fe06f") + ";margin-bottom:" + Math.round(fs * 0.35) + 'px">Min. Level: ' + lv + "</div>" : "") +
          cmpLines(lines, wtext, fs);
        el.hidden = false;
      } catch (e) { hide(); }
    }, 100);
  })();

