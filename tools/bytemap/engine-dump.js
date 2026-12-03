// Probe for tools/test/region-walk.js (test engine built with ROTK_CARDS): each game's card table, base64.
(() => { const M = window.__wideM; if (!M || !M._rotk_cards_table) return 'not a card-check engine';
  const n = M._rotk_cards_size(), out = { size: n, games: [] };
  for (const g of [0, 1]) { const p = M._rotk_cards_table(g), h = M.HEAPU8.subarray(p, p + n); let s = '';
    for (let i = 0; i < n; i += 0x8000) s += String.fromCharCode.apply(null, h.subarray(i, i + 0x8000));
    out.games.push({ b64: btoa(s), dropped: M._rotk_cards_dropped(g) }); }
  return out; })()
