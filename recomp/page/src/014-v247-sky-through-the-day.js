//@ module: 014-v247-sky-through-the-day.js
//@ feature: v247 sky through the day: each outside level's sky colours (its sky palette bank) move between its morning, noon,
//@ from: v295 page lines 5828-5862
//@ iwram: 0x41B0 0x41F8
//@ ewram: 0x1B090 0x48000
//@ reads: __LORE __mp __wideM
  // v247 sky through the day: each outside level's sky colours (its sky palette bank) move between its morning, noon,
  // dusk and night keyframes, written into palette RAM; outside online play also into the game's own palette copy
  // (EWRAM 0x1B090, which screen fades read) so a level fades in with the right sky. Online leaves EWRAM alone (the two
  // pages compare it). Written only while the bank still holds the level's own colours or ours, never during a fade
  // or after the game swaps palettes.
  (() => {
    const dec = (h) => { const o = []; for (let i = 0; i < 15; i++) o.push(parseInt(h.substr(i * 4 + 2, 2) + h.substr(i * 4, 2), 16)); return o; };
    const cache = {}; let last = null, lastLv = -1;
    const get = (lv) => { if (lv in cache) return cache[lv]; const s = window.__LORE.sky[lv];
      return (cache[lv] = s ? { bank: s[0], base: dec(s[1]), keys: s[2].map((h) => dec(h).map((v) => [v & 31, (v >> 5) & 31, (v >> 10) & 31])) } : null); };
    const same = (H, at, a) => { for (let i = 0; i < 15; i++) if ((H[at + i * 2] | (H[at + i * 2 + 1] << 8)) !== a[i]) return false; return true; };
    const eq = (H, x, y) => { for (let i = 0; i < 30; i++) if (H[x + i] !== H[y + i]) return false; return true; };
    const put = (H, at, a) => { for (let i = 0; i < 15; i++) { H[at + i * 2] = a[i] & 255; H[at + i * 2 + 1] = a[i] >> 8; } };
    const step = () => {
      requestAnimationFrame(step);   // every picture, so a level never shows its own sky for a moment before ours
      try {
        const M = window.__wideM; if (!M || !M._rotk_iwram || !M._rotk_ewram || !window.__LORE) return;
        // The shown game: online = this page's player, otherwise game 0. In 2-player engines the palette RAM sits
        // 0x48000 after the game's EWRAM (rotk_pal only knows the 1-player game).
        const mp = window.__mp, link = !!(M._rotk_link_on && M._rotk_link_on()), on = !!(mp && mp.online && mp.ewram);
        const H = M.HEAPU8, b = on ? mp.iwram() : M._rotk_iwram(), ew0 = on ? mp.ewram() : M._rotk_ewram(), st = H[b + 0x41B0], lv = H[b + 0x41F8];
        if (lv !== lastLv) { last = null; lastLv = lv; }
        let sk = lv; try { const rg = window.__regionOf && window.__regionOf(lv); if (rg && "sky" in rg) sk = rg.sky; } catch (e) {}   // v336: a shared slot's region may keep its own palette's sky (null)
        const s = st === 1 && sk != null ? get(sk) : null; if (!s) return;
        const w = LIGHT_LOOKS.phaseW(), tgt = [];
        for (let i = 0; i < 15; i++) { let r = 0, g = 0, bl = 0; for (let k = 0; k < 4; k++) { const c = s.keys[k][i]; r += c[0] * w[k]; g += c[1] * w[k]; bl += c[2] * w[k]; }
          tgt.push(Math.round(r) | (Math.round(g) << 5) | (Math.round(bl) << 10)); }
        const pal = (link || !M._rotk_pal ? ew0 + 0x48000 : M._rotk_pal()) + s.bank * 32 + 2;
        const ew = on ? -1 : ew0 + 0x1B090 + s.bank * 32 + 2;
        const ours = (at) => same(H, at, s.base) || (last && same(H, at, last));
        if (ew >= 0 && ours(ew)) { const steady = eq(H, pal, ew); put(H, ew, tgt); if (steady) put(H, pal, tgt); last = tgt; }
        else if (ours(pal)) { put(H, pal, tgt); last = tgt; }
      } catch (e) {}
    };
    requestAnimationFrame(step);
  })();
