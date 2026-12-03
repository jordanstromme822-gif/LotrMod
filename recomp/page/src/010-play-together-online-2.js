//@ module: 010-play-together-online-2.js
//@ feature: ---------------- Play together: online 2-player link play (Jordan, 2026-11-06) ----------------
//@ from: v293 page lines 4572-4716
//@ sets: __onlineMenu __onlineStart
//@ reads: __mp
//@ elements: mpCancel mpField mpGames mpHost mpPick mpStatus p2Pick play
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
  $("mpCancel").addEventListener("click", () => { mpReset(); $("mpField").hidden = true; $("play").hidden = false; $("play").textContent = "Play game"; });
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
    try { await mpRoom.presence({ role: "h", cfg, crc, sav, level }); await lobby.presence({ host: { room: name, at: Date.now() } }); }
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

