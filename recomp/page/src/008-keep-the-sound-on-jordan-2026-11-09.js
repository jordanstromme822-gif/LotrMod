//@ module: 008-keep-the-sound-on-jordan-2026-11-09.js
//@ feature: Keep the sound on (Jordan, 2026-11-09: "Audio doesn't work"). Phones suspend or interrupt the page's sound when
//@ from: v293 page lines 2879-2941
//@ sets: __e16wait __mediaState __wakeAudio
//@ reads: __enemy16 __enemy16P __onlineStart __preAudio __slog
//@ elements: mpCancel mpField p2Load play playStatus
  // Keep the sound on (Jordan, 2026-11-09: "Audio doesn't work"). Phones suspend or interrupt the page's sound when
  // the app is left, a call or notification comes in, or the screen locks, and nothing turned it back on, so the game
  // stayed silent for the rest of the session. Now any tap or key, coming back to the page, and a check every second
  // resume it.
  (function keepAudio() {
    const wake = () => { const a = window.__preAudio; if (a && a.state !== "running" && a.state !== "closed") { try { const r = a.resume(); if (r && r.catch) r.catch(() => {}); } catch (e) {} } };
    ["pointerdown", "touchend", "keydown", "click"].forEach((t) => document.addEventListener(t, wake, { capture: true, passive: true }));
    document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") wake(); });
    window.addEventListener("pageshow", wake); window.addEventListener("focus", wake);
    setInterval(wake, 1000);
    window.__wakeAudio = wake;
    // iPhone (Jordan, 2026-11-09: "audio is completely gone"): the ring/silent switch mutes web audio unless the page asks
    // for media playback; iOS 17+ takes navigator.audioSession.
    // Web audio alone stays muted by the switch in the Claude app (log 2026-11-09: sound playing, session "auto"), so a
    // silent looping media element plays too: while one plays, iOS treats the page as media and lets the game be heard.
    const setSession = () => { try { if (navigator.audioSession && navigator.audioSession.type !== "playback") navigator.audioSession.type = "playback"; } catch (e) {} };
    setSession();
    let mel = null;
    const media = () => {
      setSession();
      try {
        if (!mel) { mel = document.createElement("audio"); mel.src = "data:audio/wav;base64,UklGRsQPAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YaAPAACAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICA"; mel.loop = true; mel.setAttribute("playsinline", ""); mel.setAttribute("webkit-playsinline", ""); mel.preload = "auto"; mel.volume = 1; mel.style.display = "none"; document.body.appendChild(mel); }
        if (mel.paused) { const r = mel.play(); if (r && r.catch) r.catch(() => {}); }
      } catch (e) {}
    };
    ["pointerdown", "touchend", "keydown", "click"].forEach((t) => document.addEventListener(t, media, { capture: true, passive: true }));
    window.__mediaState = () => (mel ? (mel.paused ? "paused" : "playing") : "none");
    // The game's volume is turned down while P2 joins and faded back in after; if anything leaves it down (a fade on a
    // stopped clock, a join that ended early), put it back once nothing is loading.
    let lowSince = 0;
    setInterval(() => {
      try {
        const g = window.GbrHost && window.GbrHost.gain, ld = document.getElementById("p2Load");
        if (!g || (ld && !ld.hidden)) { lowSince = 0; return; }
        if (g.gain.value > 0.5) { lowSince = 0; return; }
        if (!lowSince) lowSince = performance.now();
        if (performance.now() - lowSince > 8000) { const c = g.context; g.gain.cancelScheduledValues(0); g.gain.setValueAtTime(1.1, c.currentTime); g.gain.value = 1.1; lowSince = 0; try { window.__slog && window.__slog("sound: volume was left down, put back"); } catch (e) {} }
      } catch (e) {}
    }, 1000);
  })();
  // A 2-player online game picked from the game's own Multiplayer menu (Jordan, 2026-11-08) reloads the page with the
  // choice kept; the Play tap then hosts or joins (that tap also lets the sound start on phones).
  let onlinePick = null;
  try { onlinePick = JSON.parse(sessionStorage.getItem("rotk-online") || "null"); } catch (e) {}
  if (onlinePick) { $("play").textContent = onlinePick.host ? "Host the 2-player game" : "Join " + (onlinePick.name || "your friend") + "’s game"; }
  $("play").addEventListener("click", () => {
    if (!onlinePick) {
      // v178: wait for the enemies' 16-facing pictures (up to 20 s) so a quick Play tap doesn't start without them.
      if (!window.__enemy16 && window.__enemy16P) {
        if (window.__e16wait) return; window.__e16wait = true;
        unlockAudio(); setStatus($("playStatus"), "Loading hero and enemy pictures…", "");
        Promise.race([window.__enemy16P, new Promise((ok) => setTimeout(ok, 20000))]).then(() => { setStatus($("playStatus"), "", ""); startGame(null); });
        return;
      }
      startGame(null); return;
    }
    const o = onlinePick; onlinePick = null;
    try { sessionStorage.removeItem("rotk-online"); } catch (e) {}
    $("play").hidden = true; $("mpField").hidden = false; $("mpCancel").hidden = false;
    window.__onlineStart(o);
  });
  // Always Modded, Wide, smooth 60 (Jordan, 2026-11-08: no choices on the setup screen any more).
  try { localStorage.setItem("rotk-view", "wide"); localStorage.removeItem("rotk-motion"); } catch (e) {}
