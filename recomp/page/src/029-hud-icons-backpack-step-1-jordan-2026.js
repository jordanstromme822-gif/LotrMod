//@ module: 029-hud-icons-backpack-step-1-jordan-2026.js
//@ feature: HUD icons (Backpack step 1, Jordan 2026-11-12): Ent Water, Fresh and Dried Kingsfoil at the top right while playing,
//@ from: v294 page lines 8468-8509
//@ iwram: 0x3C00 0x3F59 0x41B0
//@ reads: __mp __wideM
//@ elements: mpCanvas
  // HUD icons (Backpack step 1, Jordan 2026-11-12): Ent Water, Fresh and Dried Kingsfoil at the top right while playing,
  // with their counts; an icon turns red when it is at 0. Read from the local hero: 0x03003C00 + 0x1AC*p, +0x1A9 bit0 Ent
  // Water full, +0x1AA low nibble Fresh Kingsfoil, high nibble Dried Kingsfoil.
  (function hudItems() {
    const ICON = {
      ent: (c) => '<svg viewBox="0 0 16 16" width="100%" height="100%"><path d="M6 1.5h4v1.6l-.6.7v2.4l3.4 5.2a2.2 2.2 0 0 1-1.8 3.4H5a2.2 2.2 0 0 1-1.8-3.4l3.4-5.2V3.8L6 3.1z" fill="' + c[0] + '" stroke="#0b0806" stroke-width="1"/><path d="M4.6 10.4h6.8l1 1.6a1.2 1.2 0 0 1-1 1.8H4.6a1.2 1.2 0 0 1-1-1.8z" fill="' + c[1] + '"/></svg>',
      leaf: (c) => '<svg viewBox="0 0 16 16" width="100%" height="100%"><path d="M3 13.5C2.5 7 7 2.5 13.5 2.5 13.5 9 9 13.5 3 13.5z" fill="' + c[0] + '" stroke="#0b0806" stroke-width="1"/><path d="M3.2 13.3 11 5.3" stroke="' + c[1] + '" stroke-width="1.1" fill="none"/></svg>',
    };
    const RED = ["#7a2a24", "#ff6450"];
    let el = null, shown = "";
    setInterval(() => {
      try {
        const M = window.__wideM, hide = () => { if (el && !el.hidden) { el.hidden = true; shown = ""; } };
        if (!M || !M.HEAPU8 || !document.body.classList.contains("playing")) return hide();
        const me = (window.__mp && window.__mp.me) || 0;
        const iw = M._rotk_link_iwram ? M._rotk_link_iwram(me) : M._rotk_iwram();
        if (!iw) return hide();
        const H8 = M.HEAPU8;
        if (H8[iw + 0x41B0] !== 1) return hide();
        const hero = iw + 0x3C00 + 0x1AC * (H8[iw + 0x3F59] & 1);
        const ent = H8[hero + 0x1A9] & 1, kf = H8[hero + 0x1AA], fresh = kf & 15, dried = kf >> 4;
        const cv = document.getElementById("mpCanvas"); if (!cv) return hide();
        const r = cv.getBoundingClientRect(); if (!r.width) return hide();
        const s = Math.max(18, Math.round(r.height * 0.06));
        const key = [ent, fresh, dried, Math.round(r.right), Math.round(r.top), s].join("/");
        if (key === shown && !el.hidden) return;
        shown = key;
        if (!el) { el = document.createElement("div"); el.id = "hudItems"; el.hidden = true; document.body.appendChild(el); }
        el.style.cssText = "position:fixed;z-index:26;pointer-events:none;display:flex;gap:" + Math.round(s * 0.35) + "px;align-items:center;" +
          "right:" + Math.round(window.innerWidth - r.right + s * 0.4) + "px;top:" + Math.round(r.top + s * 0.35) + "px;padding:" + Math.round(s * 0.18) + "px " + Math.round(s * 0.35) + "px;" +
          "border-radius:" + Math.round(s * 0.5) + "px;background:rgba(8,6,4,0.55);font:700 " + Math.round(s * 0.55) + "px/1 var(--ui, system-ui, sans-serif);";
        const one = (name, svg, n) => '<span title="' + name + '" style="display:inline-flex;align-items:center;gap:' + Math.round(s * 0.12) + 'px;color:' + (n ? "#f3ead6" : "#ff6450") + '">' +
          '<span style="display:inline-block;width:' + s + "px;height:" + s + 'px">' + svg + "</span>" + n + "</span>";
        el.innerHTML = one("Ent Water", ICON.ent(ent ? ["#7cc8e8", "#3a9a5a"] : RED), ent) +
          one("Fresh Kingsfoil", ICON.leaf(fresh ? ["#5fc444", "#2a6a1e"] : RED), fresh) +
          one("Dried Kingsfoil", ICON.leaf(dried ? ["#b8943e", "#6a5020"] : RED), dried);
        el.hidden = false;
      } catch (e) { if (el) el.hidden = true; }
    }, 200);
  })();


