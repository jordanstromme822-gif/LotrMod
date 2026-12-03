// Init script (PASSES=1 INJ=...): keep the test engine's card observers on (a 2-player game makes its machines later).
(() => { if (location.hostname !== 'site.test') return; setInterval(() => { const M = window.__wideM;
  if (M && M._rotk_cards_on && window.GbrHost && GbrHost.frames > 2) window.__cardsOn = M._rotk_cards_on(1); }, 1000); })();
