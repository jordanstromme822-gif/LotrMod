//@ module: 021-page-side-of-the-wide-view-engine-pictu.js
//@ feature: Page side of the wide-view engine: pictures, buttons and sound go through one shared block in the engine's memory.
//@ from: v294 page lines 6608-6613
//@ sets: __wideHold
  // Page side of the wide-view engine: pictures, buttons and sound go through one shared block in the engine's memory.
  window.__wideHold = (ms) => {
    WideHost.holdT = performance.now() + ms;
    const g = WideHost.gain; if (!g || !g.gain || g.gain.value === 0) return;
    const v = g.gain.value; g.gain.value = 0; setTimeout(() => { if (g.gain.value === 0) g.gain.value = v; }, ms);
  };
