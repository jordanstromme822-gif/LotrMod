// online-pair.js ENDPROBE for the champions (v350): each page's kept first kills and both games' bits
(() => { const M = (window.__mp && window.__mp.M) || window.__wideM, H = M.HEAPU8;
  const b = (g) => { const e = M._rotk_link_ewram(g) + 0x3FFB0; return (H[e] | H[e + 1] << 8 | H[e + 2] << 16 | H[e + 3] << 24) >>> 0; };
  return { kept: localStorage.getItem('rotk-champions'), bits: [b(0), b(1)], hash: M._rotk_link_hash ? M._rotk_link_hash() : null }; })()
