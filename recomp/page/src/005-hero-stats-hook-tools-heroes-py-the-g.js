//@ module: 005-hero-stats-hook-tools-heroes-py-the-g.js
//@ feature: Hero stats hook (tools/heroes.py): the game's "set starting attributes" function jumps to a routine that
//@ from: v294 page lines 2395-2582
//@ sets: __romInCloud
//@ elements: dlGame dlStatus drop play rom romBuiltIn romBuiltStatus romStatus
  // Hero stats hook (tools/heroes.py): the game's "set starting attributes" function jumps to a routine that
  // reads TABLE. Routine and table go in the Spanish text bank (English only), so the game stays 16 MB.
  const GAME_CRC = 0x7590ebfa;
  const HEROES_HOOK = "10b50006000e0c06240e072811d81c4a0301d2181b49d62040006043401811884185518881859188c185d188018611894186154b1847000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000e70908003c0003b35e0208";
  function installHeroes(src) {
    if (crc32(src) !== GAME_CRC) throw new Error("This game file is a different version from the one the mod was made for.");
    const g = src.slice();
    for (let i = 1; i < 5; i++) g.set([0x0c, 0x50, 0x07, 0x08], 0x289A10 + 4 * i); // every language -> English
    for (let i = 0; i < HEROES_HOOK.length / 2; i++) g[0x9E600 + i] = parseInt(HEROES_HOOK.substr(i * 2, 2), 16);
    g.set([0x00, 0x4b, 0x18, 0x47, 0x01, 0xe6, 0x09, 0x08], 0x25D6C); // ldr r3,[pc]; bx r3; .word 0x0809E601
    return g;
  }

  let stats = DEFAULTS.map((r) => ({ ...r }));
  try { const saved = JSON.parse(localStorage.getItem("rotk-hero-stats") || "null"); if (Array.isArray(saved) && saved.length === 8) stats = saved; } catch (e) {}
  function saveStats() { try { localStorage.setItem("rotk-hero-stats", JSON.stringify(stats)); } catch (e) {} }
  const SKILL_TABLE = [0x28758E, 0x2875FA, 0x28761E, 0x287642, 0x287666, 0x28768A, 0x2875B2, 0x2875D6];
  const SKILL_NAMES = [
    ["Knife Toss", "Bolt Trap", "Quick Drop", "The One Ring", "Ring's Persuasion"],
    ["White Knives", "Spread Fire", "Friend of Mirkwood", "Foraging", "Silent Stride"],
    ["Sweep", "King's Command", "Sword Throw", "Numenorean Will", "Call of the Dead"],
    ["Lightning Blade", "Wisps", "Shield", "Blinding Aura", "Dash"],
    ["Double Strike", "Shieldmaiden of Rohan", "Rohan Sprint", "Shield Bash", "Forth Eorlingas!"],
    ["Axe Throw", "Whirling Attack", "Dwarven Rage", "Stoicism", "Earth Shatter"],
    ["Knife Toss", "Snare", "Galadriel's Cloak", "Cookpot Smash", "Samwise the Strong"],
    ["Berserk Attack", "Rock Throw", "Cower", "Gollum!", "Pitiful Wail"]
  ];
  const STD = [2, 4, 6, 8, 10], LATE = [12, 14, 16, 18, 20];
  const SKILL_DEFAULTS = [
    [STD, STD, STD, [1, 3, 7, 11, 15], LATE],
    [STD, [4, 7, 10, 13, 16], STD, [4, 6, 8, 10, 12], LATE],
    [STD, STD, STD, [5, 7, 9, 11, 13], LATE],
    [STD, [2, 5, 8, 11, 14], STD, [5, 7, 9, 11, 13], LATE],
    [STD, STD, [5, 7, 9, 11, 13], STD, LATE],
    [STD, STD, STD, [5, 8, 11, 14, 17], LATE],
    [STD, STD, STD, STD, LATE],
    [STD, STD, STD, [4, 6, 8, 10, 12], LATE]
  ];
  const copySkills = (t) => t.map((h) => h.map((r) => r.slice()));
  let skills = copySkills(SKILL_DEFAULTS);
  try { const saved = JSON.parse(localStorage.getItem("rotk-hero-skills") || "null"); if (Array.isArray(saved) && saved.length === 8) skills = saved; } catch (e) {}
  const saveSkills = () => { try { localStorage.setItem("rotk-hero-skills", JSON.stringify(skills)); } catch (e) {} };
  // The hero editor is gone from the setup screen (Jordan, 2026-11-08); stats and skill levels saved with it still apply.

  function setStatus(el, text, kind) { el.textContent = text; el.className = "status" + (kind ? " " + kind : ""); }

  // Remember the game file in this browser only (IndexedDB). It is never uploaded.
  const idb = (mode, fn) => new Promise((res, rej) => {
    const open = indexedDB.open("rotk-playroom", 1);
    open.onupgradeneeded = () => open.result.createObjectStore("files");
    open.onerror = () => rej(open.error);
    open.onsuccess = () => { const tx = open.result.transaction("files", mode); const r = fn(tx.objectStore("files")); tx.oncomplete = () => res(r && r.result); tx.onerror = () => rej(tx.error); };
  });
  function acceptRom(buf, name, remembered) {
    const code = String.fromCharCode(...buf.slice(0xAC, 0xB0));
    if (code !== "BLRE") {
      romBytes = null; $("play").disabled = true; $("drop").classList.remove("ready");
      setStatus($("romStatus"), "That file isn't the US/Europe Return of the King (game code BLRE). Pick that version.", "bad");
      return false;
    }
    if (buf.length !== 0x1000000) {
      romBytes = null; $("play").disabled = true; $("drop").classList.remove("ready");
      setStatus($("romStatus"), "This looks like an already-modded copy. Pick the original 16 MB file.", "bad");
      return false;
    }
    romBytes = buf; $("play").disabled = false; $("drop").classList.add("ready");
    setStatus($("romStatus"), "Found: " + name, "ok");
    $("drop").hidden = true; $("romBuiltIn").hidden = false; setStatus($("romBuiltStatus"), "Built into your Play Room.", "ok");
    return true;
  }
  // The game is part of the Play Room (Jordan, 2026-11-06): there is no way to remove it.
  // It is kept in this browser and, privately, on the player's own account (data/users/<id>/, which
  // nobody else can read, even if the page is shared). A browser that has lost it gets it back from
  // the account by itself; the file picker shows only if neither copy exists.
  const ROM_CHUNK = 190000;
  const cloud = (async () => {
    const use = window.claude && window.claude.use; if (!use) return null;
    const [db, user] = await Promise.all([use("db"), use("user")]); if (!db || !user) return null;
    const id = await user.id(); if (!id) return null;
    return { db, base: "data/users/" + id + "/" };
  })().catch(() => null);
  // One-time check for the recompiled-game experiment (2026-11-07): can this page use WebAssembly threads?
  cloud.then((c) => { if (!c) return; let tc = false; try { tc = WebAssembly.validate(new Uint8Array([0,97,115,109,1,0,0,0,1,4,1,96,0,0,3,2,1,0,10,6,1,4,0,18,0,11])); } catch (e) {}
    return c.db.doc(c.base + "env-probe").set({ coi: !!window.crossOriginIsolated, sab: typeof SharedArrayBuffer === "function", tailcall: tc, ua: navigator.userAgent.slice(0, 160), at: Date.now() }); }).catch(() => {});
  const toB64 = (b) => { let t = ""; for (let i = 0; i < b.length; i += 0x8000) t += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return btoa(t); };
  const fromB64 = (t) => Uint8Array.from(atob(t), (c) => c.charCodeAt(0));
  const pipe = async (bytes, stream) => new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
  async function romFromCloud() {
    const c = await cloud; if (!c) return null;
    const meta = await c.db.doc(c.base + "rom-meta").get();
    if (!meta.exists) return null;
    const m = meta.data(), parts = new Array(m.chunks); let done = 0, next = 0;
    const worker = async () => { while (next < m.chunks) { const i = next++; const d = await c.db.doc(c.base + "rom-" + i).get(); parts[i] = fromB64(d.data().d); done++; setStatus($("romBuiltStatus"), "Loading your game " + Math.round(done * 100 / m.chunks) + "%", ""); } };
    await Promise.all(Array.from({ length: 12 }, worker)); // 12 at a time: each piece is a round trip
    const gz = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); let o = 0; parts.forEach((p) => { gz.set(p, o); o += p.length; });
    const rom = await pipe(gz, new DecompressionStream("gzip"));
    if (crc32(rom) !== m.crc) return null;
    return rom;
  }
  async function romToCloud(rom) {
    const c = await cloud; if (!c) return;
    const crc = crc32(rom), meta = await c.db.doc(c.base + "rom-meta").get();
    if (meta.exists && meta.data().crc === crc) return;
    const gz = await pipe(rom, new CompressionStream("gzip")), n = Math.ceil(gz.length / ROM_CHUNK);
    for (let i = 0; i < n; i++) await c.db.doc(c.base + "rom-" + i).set({ d: toB64(gz.subarray(i * ROM_CHUNK, (i + 1) * ROM_CHUNK)) });
    await c.db.doc(c.base + "rom-meta").set({ crc, size: rom.length, chunks: n, at: Date.now() });
    window.__romInCloud = true;
  }
  const showPicker = () => { $("romBuiltIn").hidden = true; $("drop").hidden = false; setStatus($("romStatus"), "One time only: US/Europe version, 16 MB. After this it's part of your Play Room.", ""); };
  $("rom").addEventListener("change", async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    const buf = new Uint8Array(await f.arrayBuffer());
    if (acceptRom(buf, f.name, false)) {
      try { await idb("readwrite", (st) => st.put({ name: "rotk.gba", data: buf }, "rom")); } catch (err) {}
      romToCloud(buf).catch(() => {});
    }
  });
  // Fetch the emulator's files while the page is open, so pressing Play doesn't wait for the download.
  setTimeout(() => {
    ["emu/loader.js", "emu/src/emulator.js", "emu/src/shaders.js", "emu/src/GameManager.js", "emu/src/storage.js", "emu/src/gamepad.js", "emu/src/nipplejs.js",
     "emu/src/compression.js", "emu/src/socket.io.min.js", "emu/emulator.css", "emu/localization/en-US.json", "emu/compression/extract7z.js",
     "emu/cores/reports/mgba.json"].forEach((u) => { try { fetch(u).catch(() => {}); } catch (e) {} });
    // The game core (1 MB) is kept in the browser after the first Play; fetch it early only if it isn't there yet.
    try {
      const o = indexedDB.open("EmulatorJS-core", 1);
      o.onupgradeneeded = () => { if (!o.result.objectStoreNames.contains("core")) o.result.createObjectStore("core"); };
      // The emulator picks the WebGL2 core on its very first run and the legacy one after that, so warm whichever is missing.
      o.onsuccess = () => { try { const st = o.result.transaction(["core"], "readonly").objectStore("core");
        ["mgba-wasm.data.wasm", "mgba-legacy-wasm.data.wasm"].forEach((k) => { const g = st.get(k); g.onsuccess = () => { if (!g.result) fetch("emu/cores/" + k).catch(() => {}); }; }); } catch (e) {} };
    } catch (e) {}
  }, 300);
  (async () => {
    $("romBuiltIn").hidden = false; setStatus($("romBuiltStatus"), "Loading your game\u2026", "");
    try { const saved = await idb("readonly", (st) => st.get("rom")); if (saved && saved.data && !romBytes) acceptRom(new Uint8Array(saved.data), saved.name, true); } catch (err) {}
    if (romBytes) { romToCloud(romBytes).catch(() => {}); }
    else {
      let rom = null; try { rom = await romFromCloud(); } catch (err) {}
      if (rom && acceptRom(rom, "rotk.gba", true)) { try { await idb("readwrite", (st) => st.put({ name: "rotk.gba", data: rom }, "rom")); } catch (err) {} }
      else showPicker();
    }
    if (romBytes) setStatus($("romBuiltStatus"), "Built into your Play Room.", "ok");
    let auto = false; try { auto = sessionStorage.getItem("rotk-autoplay") === "1"; sessionStorage.removeItem("rotk-autoplay"); } catch (err) {}
    if (auto && romBytes) $("play").click();
  })();

  // Builds the game the player chose from their own game file (shared by solo play and 2-player games).
  // Game file download, for the owner only (it's Jordan's own copy; friends never get it).
  // The download list doesn't allow .gba, so the file goes inside a plain (stored) .zip.
  function zipOne(name, data) {
    const crcT = new Int32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; crcT[n] = c; }
    let crc = -1; for (let i = 0; i < data.length; i++) crc = crcT[(crc ^ data[i]) & 0xff] ^ (crc >>> 8); crc = (crc ^ -1) >>> 0;
    const nm = new TextEncoder().encode(name), d = new Date();
    const dt = ((d.getFullYear() - 1980) << 9 | (d.getMonth() + 1) << 5 | d.getDate()), tm = (d.getHours() << 11 | d.getMinutes() << 5 | (d.getSeconds() >> 1));
    const lh = new DataView(new ArrayBuffer(30)), ch = new DataView(new ArrayBuffer(46)), end = new DataView(new ArrayBuffer(22));
    lh.setUint32(0, 0x04034b50, true); lh.setUint16(4, 20, true); lh.setUint16(10, tm, true); lh.setUint16(12, dt, true);
    lh.setUint32(14, crc, true); lh.setUint32(18, data.length, true); lh.setUint32(22, data.length, true); lh.setUint16(26, nm.length, true);
    ch.setUint32(0, 0x02014b50, true); ch.setUint16(4, 20, true); ch.setUint16(6, 20, true); ch.setUint16(12, tm, true); ch.setUint16(14, dt, true);
    ch.setUint32(16, crc, true); ch.setUint32(20, data.length, true); ch.setUint32(24, data.length, true); ch.setUint16(28, nm.length, true);
    const cdAt = 30 + nm.length + data.length;
    end.setUint32(0, 0x06054b50, true); end.setUint16(8, 1, true); end.setUint16(10, 1, true); end.setUint32(12, 46 + nm.length, true); end.setUint32(16, cdAt, true);
    return new Blob([lh.buffer, nm, data, ch.buffer, nm, end.buffer], { type: "application/zip" });
  }
  (async () => {
    try {
      const c = window.claude; if (!c || !c.use) return;
      const [u, dl] = await Promise.all([c.use("user"), c.use("downloads")]);
      if (!u || !dl || !u.isOwner()) return;
      $("dlGame").hidden = false;
      const ready = () => { $("dlGame").disabled = !romBytes; };
      ready(); const t = setInterval(() => { ready(); if (romBytes) clearInterval(t); }, 500);
      $("dlGame").addEventListener("click", async () => {
        if (!romBytes) return;
        const mod = document.querySelector('input[name="mod"]:checked').value, base = mod === "none" ? "rotk-original" : "rotk-modded";
        $("dlGame").disabled = true; setStatus($("dlStatus"), "Getting the file ready…");
        try {
          const game = buildGame(mod).subarray(0, 0x1000000); // v176: the 1-player 360 pictures stay in the page
          const blob = zipOne(base + ".gba", game);
          await dl.save({ filename: base + ".zip", data: blob });
          setStatus($("dlStatus"), "Saved " + base + ".zip.", "ok");
        } catch (e) {
          const code = e && e.code;
          setStatus($("dlStatus"), code === "declined" ? "Download cancelled." : code === "rate_limited" ? "Another download is still waiting. Try again in a moment." : "Couldn't download the file" + (e && e.message ? ": " + e.message : "."), code === "declined" ? "" : "bad");
        }
        $("dlGame").disabled = false;
      });
    } catch (e) {}
  })();
