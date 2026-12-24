//@ module: 010-play-together-online-2.js
//@ feature: ---------------- Play together: online 2-player link play (Jordan, 2026-11-06) ----------------
//@ from: v295 page lines 4572-4716
//@ sets: __hub __onlineMenu __onlineStart
//@ reads: __hubOff __mp
//@ elements: hub mpCancel mpField mpGames mpHost mpPick mpStatus p2Pick play
  // ---------------- Play together: online 2-player link play (Jordan, 2026-11-06) ----------------
  // Both players' pages run BOTH linked GBAs (emu/link.js, built from tools/link) from the same game and
  // saves, and feed them the same buttons on the same frame, so the two copies stay identical and no
  // pictures are sent. Buttons, and the saves at the start, travel through the room "presence" that
  // everyone viewing can set. The host is player 1 (the link master), the guest is player 2.
  const MP = { delay: 6, keep: 40 };
  const LIBRETRO_TO_GBA = { 8: 1, 0: 2, 2: 4, 3: 8, 7: 16, 6: 32, 4: 64, 5: 128, 11: 256, 10: 512 };
  const QS_BIT = 0x400; // not a GBA button: "switch on Quick Skill Select" for that player's GBA on this frame
  const enc64 = (b) => { let t = ""; for (let i = 0; i < b.length; i++) t += String.fromCharCode(b[i]); return btoa(t); };
  const dec64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
  let lobby = null, userApi = null, dbApi = null, myId = null, mpRoom = null, mpBusy = false;
  const mpStatus = (t, k) => setStatus($("mpStatus"), t, k || "");
  const saveDoc = (mod) => "data/users/" + myId + "/save-" + ({ none: "rotk-original", modded: "rotk-modded" }[mod] || "rotk").replace(/[^\w-]/g, "_");
  async function loadMySave(mod) {
    // null means the save couldn't be read: never start with an empty save in that case.
    try { const snap = await Promise.race([dbApi.doc(saveDoc(mod)).get(), new Promise((_, r) => setTimeout(() => r(new Error("timeout")), 10000))]); const d = snap.exists ? snap.data() : null; return d && typeof d.data === "string" ? d.data : ""; } catch (e) { return null; }
  }
  // Build the game with the host's choices (mod, hero stats, skill levels) without changing this player's own.
  function buildWithCfg(cfg) {
    const keepStats = stats, keepSkills = skills;
    try { if (Array.isArray(cfg.stats)) stats = cfg.stats; if (Array.isArray(cfg.skills)) skills = cfg.skills; return buildGame(cfg.mod === "none" ? "none" : "modded"); }
    finally { stats = keepStats; skills = keepSkills; }
  }
  function mpReset(msg, kind) {
    mpBusy = false; $("mpCancel").hidden = true; $("mpHost").disabled = !lobby;
    try { lobby && lobby.presence({ host: null }); } catch (e) {}
    try { mpRoom && mpRoom.leave(); } catch (e) {} mpRoom = null;
    mpStatus(msg || "Host a game, or join one a friend is hosting.", kind);
  }
  async function renderLobby() {
    if (!lobby) return;
    const hosts = lobby.peers().filter((p) => !p.sameTab && p.presence && p.presence.host && typeof p.presence.host.room === "string" && /^rotk-[a-z0-9]{4,20}$/.test(p.presence.host.room));
    let profs = {}; const ids = hosts.map((p) => p.by).filter(Boolean);
    if (ids.length) { try { profs = await userApi.profiles(ids); } catch (e) {} }
    const list = $("mpGames");
    list.replaceChildren(...hosts.map((p) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "chip mp-join";
      b.textContent = "Join " + ((p.by && profs[p.by] && profs[p.by].name) || "a friend") + "’s game";
      b.addEventListener("click", () => joinGame(p.presence.host.room));
      return b;
    }));
    list.hidden = !hosts.length;
  }
  (async () => {
    try {
      const c = window.claude; if (!c || !c.use) throw 0;
      [lobby, userApi, dbApi] = await Promise.all([c.use("room"), c.use("user"), c.use("db")]);
      if (!lobby || !userApi || !dbApi) throw 0;
      myId = await userApi.id(); if (!myId) throw 0;
      lobby.onPeers(renderLobby);
      $("mpHost").disabled = false;
    } catch (e) { lobby = null; }
  })();
  $("mpCancel").addEventListener("click", () => { mpReset(); $("mpField").hidden = true; $("play").hidden = false; $("play").textContent = "Play game"; try { window.__hub && window.__hub.show(); } catch (e) {} });
  window.__onlineStart = async (o) => {
    mpStatus("Getting 2-player ready…");
    for (let i = 0; i < 60 && (!lobby || !romBytes); i++) await new Promise((r) => setTimeout(r, 250));
    if (!lobby) { mpStatus("2-player games need you signed in to Claude on this page.", "bad"); return; }
    if (o.host) hostGame(o.level); else joinGame(o.join);
  };
  // The game's Multiplayer menu (title screen) opens this list: host a game, or join one a friend is hosting.
  window.__onlineMenu = () => {
    if (!lobby || (window.__mp && !window.__mp.wide)) return false;
    let el = document.getElementById("mpPick");
    if (!el) { el = document.createElement("div"); el.id = "mpPick"; const host = $("p2Pick"); (host ? host.parentElement : document.body).appendChild(el); }
    el.innerHTML = ""; el.hidden = false;
    const add = (label, fn, cls) => { const b = document.createElement("button"); b.type = "button"; b.textContent = label; if (cls) b.className = cls; b.addEventListener("click", (e) => { e.preventDefault(); e.stopPropagation(); fn(); }); el.appendChild(b); };
    const h = document.createElement("div"); h.className = "p2-title"; h.textContent = "Play together online"; el.appendChild(h);
    const n = document.createElement("div"); n.className = "p2-note"; n.textContent = "Save first: the page restarts into the 2-player game. Your friend needs access to this Play Room."; el.appendChild(n);
    const go = (o) => { try { sessionStorage.setItem("rotk-online", JSON.stringify(o)); } catch (e) {} location.reload(); };
    // Hosting asks for the level first (Jordan, 2026-11-09): the game's path screen, or any mission; your friend starts there too.
    add("Host a game", () => {
      el.innerHTML = "";
      const t = document.createElement("div"); t.className = "p2-title"; t.textContent = "Pick a level"; el.appendChild(t);
      const m = document.createElement("div"); m.className = "p2-note"; m.textContent = "You and your friend start here."; el.appendChild(m);
      add("Story (pick on the path screen)", () => go({ host: 1 }), "p2-main");
      levelList(el, add, (lv) => go({ host: 1, level: lv }));
      add("Cancel", () => { el.hidden = true; });
    }, "p2-main");
    const hosts = lobby.peers().filter((p) => !p.sameTab && p.presence && p.presence.host && typeof p.presence.host.room === "string" && /^rotk-[a-z0-9]{4,20}$/.test(p.presence.host.room));
    (async () => {
      let profs = {}; try { const ids = hosts.map((p) => p.by).filter(Boolean); if (ids.length) profs = await userApi.profiles(ids); } catch (e) {}
      for (const p of hosts) { const nm = (p.by && profs[p.by] && profs[p.by].name) || "a friend"; add("Join " + nm + "’s game", () => go({ join: p.presence.host.room, name: nm }), "p2-hero"); }
      add("Cancel", () => { el.hidden = true; });
    })();
    return true;
  };
  $("mpHost").addEventListener("click", () => hostGame());
  async function hostGame(level) {
    level = level > 0 && level < 256 ? level | 0 : 0;
    if (!romBytes || mpBusy || !lobby) return;
    mpBusy = true; unlockAudio(); $("mpHost").disabled = true;
    const cfg = { mod: document.querySelector('input[name="mod"]:checked').value, stats, skills };
    let game; try { game = buildWithCfg(cfg); } catch (e) { mpReset(e.message, "bad"); return; }
    const crc = crc32(game), sav = await loadMySave(cfg.mod);
    if (sav === null) { mpReset("Couldn't load your saved games. Check your connection and try again.", "bad"); return; }
    const name = "rotk-" + Math.random().toString(36).slice(2, 10).replace(/[^a-z0-9]/g, "x");
    try { mpRoom = await lobby.join(name); } catch (e) { mpReset("Couldn't open a game room. Try again in a moment.", "bad"); return; }
    try { await mpRoom.presence({ role: "h", cfg, crc, sav, level }); await lobby.presence({ host: { room: name, at: Date.now(), level } }); }
    catch (e) { mpReset("Couldn't open a game room. Try again in a moment.", "bad"); return; }
    $("mpCancel").hidden = false;
    mpStatus("Waiting for a friend to join. They open this Play Room and tap your game.");
    const room = mpRoom;
    const off = room.onPeers(() => {
      if (room !== mpRoom) { off(); return; }
      const g = room.peers().find((p) => !p.sameTab && p.presence && p.presence.role === "g");
      if (!g) return;
      if (g.presence.crc !== crc) { mpStatus("A friend tried to join, but their game file doesn't match yours.", "bad"); return; }
      if (!g.presence.ok) return;
      off(); try { lobby.presence({ host: null }); } catch (e) {}
      room.presence({ start: 1 }).catch(() => {});
      begin({ room, me: 0, mod: cfg.mod, game, level, savs: [sav, typeof g.presence.sav === "string" ? g.presence.sav : ""] });
    });
  }
  async function joinGame(name) {
    if (!romBytes || mpBusy || !lobby) return;
    mpBusy = true; unlockAudio(); $("mpHost").disabled = true; $("mpCancel").hidden = false;
    mpStatus("Joining…");
    try { mpRoom = await lobby.join(name); } catch (e) { mpReset("Couldn't reach that game. Ask your friend to host again.", "bad"); return; }
    const room = mpRoom; let built = null;
    const off = room.onPeers(async () => {
      if (room !== mpRoom) { off(); return; }
      const h = room.peers().find((p) => !p.sameTab && p.presence && p.presence.role === "h");
      if (!h || !h.presence.cfg) return;
      if (!built) {
        built = {};
        try { built.game = buildWithCfg(h.presence.cfg); } catch (e) { off(); mpReset(e.message, "bad"); return; }
        built.crc = crc32(built.game); built.sav = await loadMySave(h.presence.cfg.mod);
        if (built.sav === null) { off(); mpReset("Couldn't load your saved games. Check your connection and try again.", "bad"); return; }
        const ok = built.crc === h.presence.crc;
        await room.presence({ role: "g", crc: built.crc, sav: built.sav, ok }).catch(() => {});
        if (!ok) { off(); mpReset("Your game file doesn't match your friend's, so you can't link up.", "bad"); return; }
        mpStatus("Linked up. Starting…", "ok");
      }
      if (h.presence.start && built.game) {
        off();
        const lv = h.presence.level; begin({ room, me: 1, mod: h.presence.cfg.mod, game: built.game, level: lv > 0 && lv < 256 ? lv | 0 : 0, savs: [typeof h.presence.sav === "string" ? h.presence.sav : "", built.sav] });
      }
    });
  }
  function begin(s) {
    s.savBytes = s.savs.map((t) => { try { return t ? dec64(t) : new Uint8Array(0); } catch (e) { return new Uint8Array(0); } });
    startGame({ mod: s.mod, game: s.game, session: s });
  }
  // ---- v345 the hub (front end piece 2, plan "Diablo 2 style front end"; design in docs/findings.md "The hub") ----
  // The setup screen offers Play offline, Host a game (a level pick, then hostGame right here) and Join a game (the
  // open games from the shared room, live). #play stays underneath; window.__hubOff = 1 shows the old screen.
  (() => {
    let fromMenu = false; try { fromMenu = !!sessionStorage.getItem("rotk-online"); } catch (e) {}
    if (window.__hubOff || fromMenu || !$("play")) return;
    const css = document.createElement("style");
    css.textContent =
      '#hub{display:grid;gap:10px;margin-top:2px}#hub[hidden]{display:none}' +
      '#hub .slab{position:relative;display:grid;gap:3px;text-align:center;padding:14px 16px 12px;border-radius:12px;cursor:pointer;color:#f3dfa8;' +
      'border:1px solid rgba(232,196,106,0.55);background:linear-gradient(180deg,rgba(58,44,30,0.92),rgba(22,18,14,0.95));box-shadow:inset 0 1px 0 rgba(255,230,170,0.18),inset 0 -10px 24px rgba(0,0,0,0.45),0 6px 18px rgba(0,0,0,0.45);font:inherit}' +
      '#hub .slab b{font:700 19px/1.1 var(--display);letter-spacing:.06em;text-transform:uppercase;text-shadow:0 1px 0 #000,0 0 14px rgba(240,170,80,0.35)}' +
      '#hub .slab small{font:500 12.5px/1.3 var(--ui);color:#c9b48a}' +
      '#hub .slab.main{border-color:rgba(255,176,102,0.85);background:linear-gradient(180deg,rgba(120,60,22,0.95),rgba(40,20,10,0.96))}' +
      '#hub .slab:hover:not(:disabled){border-color:var(--gold);transform:translateY(-1px)}#hub .slab:focus-visible{outline:2px solid var(--gold);outline-offset:3px}' +
      '#hub .slab:disabled{opacity:.4;cursor:not-allowed;transform:none}' +
      '#hub .panel{display:grid;gap:6px;padding:10px;border-radius:10px;border:1px solid rgba(232,196,106,0.3);background:rgba(14,12,10,0.85)}#hub .panel[hidden]{display:none}' +
      '#hub .panel h3{margin:0 0 2px;font:700 13px/1 var(--display);letter-spacing:.1em;text-transform:uppercase;color:var(--gold);text-align:center}' +
      '#hub .row{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;background:rgba(255,255,255,0.04);border:1px solid var(--line)}' +
      '#hub .row .who{flex:1;min-width:0}#hub .row .who b{display:block;font:700 14px/1.2 var(--display);color:#f3dfa8;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
      '#hub .row .who span{font-size:12px;color:var(--muted)}#hub .empty{font-size:12.5px;color:var(--muted);text-align:center;padding:6px}' +
      '#hub .lvs{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px}#hub .lv-group{grid-column:1/-1;font:700 11px/1 var(--display);letter-spacing:.1em;text-transform:uppercase;color:#c9b48a;margin-top:4px}' +
      '#hub .note{font-size:12px;color:var(--muted);text-align:center}';
    document.head.appendChild(css);
    const hub = document.createElement("div"); hub.id = "hub";
    hub.innerHTML =
      '<button type="button" class="slab main" data-h="off"><b>Play offline</b><small>Your heroes, on your own</small></button>' +
      '<button type="button" class="slab" data-h="host"><b>Host a game</b><small>Pick where to start; a friend joins you</small></button>' +
      '<div class="panel" data-p="host" hidden><h3>Where do you start?</h3><div class="lvs"></div></div>' +
      '<button type="button" class="slab" data-h="join"><b>Join a game</b><small>Open games from friends in this Play Room</small></button>' +
      '<div class="panel" data-p="join" hidden><h3>Open games</h3><div class="list"></div></div>' +
      '<div class="note" hidden></div>';
    $("play").parentElement.insertBefore(hub, $("play"));
    const q = (sel) => hub.querySelector(sel), play = $("play");
    play.hidden = true;
    const lvName = (lv) => { if (!(lv > 0)) return "Story"; try { for (const [, list] of LEVELS) for (const [l, n] of list) if (l === lv) return n; } catch (e) {} return "Level " + lv; };
    const ago = (t) => { const m = Math.max(0, Math.round((Date.now() - (t || Date.now())) / 60000)); return m < 1 ? "just now" : m === 1 ? "1 minute" : m < 60 ? m + " minutes" : Math.round(m / 60) + " h"; };
    const hostsNow = () => { try { return lobby ? lobby.peers().filter((p) => !p.sameTab && p.presence && p.presence.host && typeof p.presence.host.room === "string" && /^rotk-[a-z0-9]{4,20}$/.test(p.presence.host.room)) : []; } catch (e) { return []; } };
    let open = "", profs = {};
    const go = (o) => { hub.hidden = true; play.hidden = true; $("mpField").hidden = false; $("mpCancel").hidden = false; window.__onlineStart(o); };
    const fillHost = () => {
      const box = q('[data-p="host"] .lvs'); if (box.childElementCount) return;
      const add = (label, fn, cls) => { const b = document.createElement("button"); b.type = "button"; b.className = "chip" + (cls ? " " + cls : ""); b.textContent = label; b.addEventListener("click", fn); box.appendChild(b); return b; };
      add("Story (pick on the path screen)", () => go({ host: 1 })).style.gridColumn = "1/-1";
      try { levelList(box, add, (lv) => go({ host: 1, level: lv })); } catch (e) {}
    };
    const fillJoin = async () => {
      const list = q('[data-p="join"] .list'), hosts = hostsNow();
      const ids = hosts.map((p) => p.by).filter((id) => id && !profs[id]);
      if (ids.length) { try { Object.assign(profs, await userApi.profiles(ids)); } catch (e) {} }
      if (!hosts.length) { list.innerHTML = '<div class="empty">No open games right now. When a friend hosts, their game shows up here.</div>'; return; }
      list.replaceChildren(...hosts.map((p) => {
        const h = p.presence.host, nm = (p.by && profs[p.by] && profs[p.by].name) || "A friend";
        const r = document.createElement("div"); r.className = "row";
        const w = document.createElement("div"); w.className = "who";
        const b = document.createElement("b"); b.textContent = nm + "\u2019s game"; const sp = document.createElement("span"); sp.textContent = lvName(h.level) + " \u00b7 waiting " + ago(h.at);
        w.append(b, sp);
        const j = document.createElement("button"); j.type = "button"; j.className = "chip"; j.textContent = "Join"; j.addEventListener("click", () => go({ join: h.room, name: nm }));
        r.append(w, j); return r;
      }));
    };
    const sync = () => {
      const ready = !play.disabled, online = !!lobby;
      q('[data-h="off"]').disabled = !ready;
      q('[data-h="host"]').disabled = !ready || !online; q('[data-h="join"]').disabled = !ready || !online;
      const n = q(".note"); n.hidden = online || !ready; n.textContent = "Playing together needs you signed in to Claude on this page.";
      if (!online && open) { open = ""; q('[data-p="host"]').hidden = q('[data-p="join"]').hidden = true; }
      const jb = q('[data-h="join"] small'), c = hostsNow().length; jb.textContent = c ? c + " open game" + (c > 1 ? "s" : "") + " now" : "Open games from friends in this Play Room";
      if (open === "join") fillJoin();
    };
    hub.addEventListener("click", (e) => {
      const b = e.target.closest("[data-h]"); if (!b || b.disabled) return;
      const h = b.dataset.h;
      if (h === "off") { play.click(); if (!window.__e16wait) hub.hidden = true; else hub.querySelectorAll("button").forEach((x) => (x.disabled = true)); return; }
      unlockAudio();
      open = open === h ? "" : h;
      q('[data-p="host"]').hidden = open !== "host"; q('[data-p="join"]').hidden = open !== "join";
      if (open === "host") fillHost(); if (open === "join") fillJoin();
    });
    let hooked = false;
    const tick = () => { if (!hooked && lobby) { hooked = true; try { lobby.onPeers(sync); } catch (e) {} } if (!hub.hidden) sync(); };
    tick(); setInterval(tick, 1000);
    let lastJoin = 0; setInterval(() => { if (open === "join" && !hub.hidden && Date.now() - lastJoin > 20000) { lastJoin = Date.now(); fillJoin(); } }, 2000);
    window.__hub = { show: () => { hub.hidden = false; play.hidden = true; $("mpField").hidden = true; sync(); }, el: hub };
  })();
