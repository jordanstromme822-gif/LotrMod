//@ module: 006-v179-the-one-engine-is-built-from-the-pa.js
//@ feature: v179: the one engine is built from the page ROM itself, so P2 games get it unchanged (all of it, past 16 MB too).
//@ from: v294 page lines 2583-2584
//@ sets: __linkRom
  // v179: the one engine is built from the page ROM itself, so P2 games get it unchanged (all of it, past 16 MB too).
  window.__linkRom = (r) => r.slice();
