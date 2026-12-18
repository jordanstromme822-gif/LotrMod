// Logic test for 043-regionsjs.html storage banking (v332 byte ranges). No ROM or browser needed:
//   node tools/test/region-banks.js
// Runs the module in a vm with a fake engine and fake region files, walks the hero through doors, and checks that the
// region the game is in or heading for is always whole in the cartridge, and that the two current regions keep
// working exactly as with two halves.
const fs = require("fs"), vm = require("vm"), path = require("path");
const src = fs.readFileSync(path.join(__dirname, "../../recomp/page/src/043-regionsjs.html"), "utf8");
const code = src.split(/<script[^>]*>/)[1].split("</script>")[0];
const MB = 0x100000, W0 = 0x1C80000;
let fails = 0; const ok = (c, m) => { if (!c) { fails++; console.log("FAIL", m); } };

function run(regions, walk, name) {
  const files = {};
  regions.forEach((r, k) => { const d = new Uint8Array(r.size); d[0] = 0x42; d[1] = 0x4D; d[4] = 1; d[8] = r.level; d.fill(k + 1, 40); files[r.file] = d; });
  const rom = new Uint8Array(0x2000000), iw = new Uint8Array(0x8000);
  const R0 = 16, HEAP = new Uint8Array(R0 + rom.length + iw.length);   // [pad | rom | iwram] (a rom pointer of 0 reads as none)
  const M = { HEAPU8: HEAP, _rotk_rom: () => R0, _rotk_rom_size: () => rom.length, _rotk_iwram: () => R0 + rom.length, _rotk_pause() {}, _rotk_link_on: () => 0 };
  let timers = [];
  const win = { __regionsTest: regions.map((r) => Object.assign({}, r)), __wideM: M };
  const ctx = { window: win, document: { visibilityState: "visible", createElement: () => ({ style: {} }), body: { appendChild() {} } },
    performance: { now: () => 0 }, setTimeout: (f) => timers.push(f), Promise, Uint8Array, Map, Set, Math,
    fetch: async (f) => ({ ok: true, arrayBuffer: async () => files[f].buffer.slice(0) }) };
  vm.createContext(ctx); vm.runInContext(code, ctx);
  const tick = async (n = 3) => { for (let k = 0; k < n; k++) { await new Promise((r) => setImmediate(r)); const t = timers; timers = []; t.forEach((f) => f()); } };
  const setLv = (nx, lv) => { HEAP[R0 + rom.length + (0x030041F8 & 0x7fff)] = nx; HEAP[R0 + rom.length + (0x03004174 & 0x7fff)] = lv; };
  const whole = (lv) => { const k = regions.findIndex((r) => (r.levels || [r.level]).includes(lv)); if (k < 0) return true; const r = regions[k];
    const a = r.at || W0; for (let x = a + 0x800; x < a + r.size; x += 997) if (HEAP[R0 + x] !== k + 1) return false; return true; };
  return (async () => {
    await tick(10); if (process.env.DBG) console.log(win.__regionsState.got.map((g) => g && g.length), win.__regionsState.err);
    for (const [from, to] of walk) {
      setLv(from, from); await tick(); ok(whole(from), name + ": in " + from);
      setLv(to, from); await tick(); ok(whole(from) && whole(to), name + ": door " + from + " -> " + to + " both whole");
      setLv(to, to); await tick(); ok(whole(to), name + ": arrived " + to);
    }
    console.log(name, "swaps", win.__regionsState.swaps);
  })();
}

// v336 slot sharing: two regions in one slot (120), picked by the hero's arrival entry (0x03003F68). Checks that the one
// the game heads for is whole, that the slot's level and object records (the 'tab' lines) are that region's, that the
// zone table lists only its zones for the slot, and that a fall (arrival 0, mode 0) stays, a save's load (mode 5) and
// campfire travel (an arrival of the other region) switch.
function shared() {
  const LT = (l) => 0x69A58 + 0x4C * l, OT = (l) => 0x6C0F0 + 12 * l;
  const hex = (v, n) => Array.from({ length: n }, () => (v & 255).toString(16).padStart(2, "0")).join("");
  const regions = [
    { level: 108, name: "Edoras", file: "E", at: W0, size: 1249776 },
    { level: 90, name: "Anorien", file: "A", at: W0 + 2 * MB, size: 303348 },
    { level: 120, name: "Eastfold", file: "EF", at: W0 + 0x250000, size: 0x130000, entries: [0, 1, 2], tab: [[LT(120), hex(0xA1, 0x4C)], [OT(120), hex(0xA2, 12)]] },
    { level: 120, name: "Druadan", file: "DR", at: W0 + 0x150000, size: 0x100000, entries: [3, 4], tab: [[LT(120), hex(0xB1, 0x4C)], [OT(120), hex(0xB2, 12)]] },
  ];
  const files = {};
  regions.forEach((r, k) => { const d = new Uint8Array(r.size); d[0] = 0x42; d[1] = 0x4D; d[4] = 1; d[8] = r.level; d[12] = k; d.fill(k + 1, 40); files[r.file] = d; });
  const rom = new Uint8Array(0x2000000), iw = new Uint8Array(0x8000);
  const R0 = 16, HEAP = new Uint8Array(R0 + rom.length + iw.length), IW = R0 + rom.length;
  const M = { HEAPU8: HEAP, _rotk_rom: () => R0, _rotk_rom_size: () => rom.length, _rotk_iwram: () => IW, _rotk_pause() {}, _rotk_link_on: () => 0 };
  HEAP.fill(0xA1, R0 + LT(120), R0 + LT(120) + 0x4C); HEAP.fill(0xA2, R0 + OT(120), R0 + OT(120) + 12);   // 007 writes one region's records at build (the page writes the picked one's anyway)
  let timers = [];
  const win = { __regionsTest: regions.map((r) => Object.assign({}, r)), __wideM: M };
  const ctx = { window: win, document: { visibilityState: "visible", createElement: () => ({ style: {} }), body: { appendChild() {} } },
    performance: { now: () => 0 }, setTimeout: (f) => timers.push(f), Promise, Uint8Array, Map, Set, Math, JSON, parseInt, localStorage: { getItem: () => null, setItem() {} },
    fetch: async (f) => ({ ok: true, arrayBuffer: async () => files[f].buffer.slice(0) }) };
  vm.createContext(ctx); vm.runInContext(code, ctx);
  const tick = async (n = 3) => { for (let k = 0; k < n; k++) { await new Promise((r) => setImmediate(r)); const t = timers; timers = []; t.forEach((f) => f()); } };
  const set = (nx, lv, e, mode = 0) => { HEAP[IW + 0x41F8] = nx; HEAP[IW + 0x4174] = lv; HEAP[IW + 0x3F68] = e; HEAP[IW + 0x41F4] = mode; };
  const whole = (k) => { const r = regions[k]; for (let x = r.at + 0x800; x < r.at + r.size; x += 997) if (HEAP[R0 + x] !== k + 1) return false; return true; };
  const tabs = (k) => HEAP[R0 + LT(120)] === (k === 2 ? 0xA1 : 0xB1) && HEAP[R0 + LT(120) + 0x4B] === (k === 2 ? 0xA1 : 0xB1) && HEAP[R0 + OT(120) + 11] === (k === 2 ? 0xA2 : 0xB2);
  const zones = (k) => { const n = HEAP[R0 + W0 + 4]; const of120 = []; for (let j = 0; j < n; j++) if (HEAP[R0 + W0 + 8 + 32 * j] === 120) of120.push(HEAP[R0 + W0 + 8 + 32 * j + 4]); return of120.length === 1 && of120[0] === k; };
  const at = (k, m) => { ok(whole(k), "shared: " + m + ": " + regions[k].name + " whole"); ok(tabs(k), "shared: " + m + ": slot records " + regions[k].name); ok(zones(k), "shared: " + m + ": zone table only " + regions[k].name); };
  return (async () => {
    await tick(10);
    set(108, 108, 0); await tick();
    set(120, 108, 1); await tick(); at(2, "Edoras -> Eastfold (arrival 1)");
    set(120, 120, 1); await tick(); at(2, "in the Eastfold");
    set(90, 120, 3); await tick(); set(90, 90, 3); await tick();
    set(120, 90, 3); await tick(); at(3, "Anorien -> Druadan (arrival 3)");
    set(120, 120, 3); await tick(); at(3, "in Druadan");
    const copy = new Uint8Array(0x2000000); copy.fill(0xA1, LT(120), LT(120) + 0x4C); win.__regionsTrack(copy); await tick();   // a P2 joining: the page's copy of the cartridge
    ok(copy[LT(120)] === 0xB1 && copy[OT(120)] === 0xB2 && copy[regions[3].at + 0x900] === 4, "shared: a joining P2's cartridge copy holds Druadan and its records");
    set(120, 120, 0, 0); await tick(); at(3, "a fall in Druadan (arrival 0) stays");
    set(120, 120, 1, 0); await tick(); at(2, "campfire travel to the Eastfold (arrival 1)");
    set(120, 120, 1); await tick();
    set(120, 120, 4, 5); await tick(); at(3, "a save made in Druadan (mode 5, arrival 4)");
    set(120, 120, 0, 5); await tick(); at(2, "a save made at the Eastfold's start (mode 5, arrival 0)");
    ok(win.__regionOf(120).name === "Eastfold", "shared: __regionOf");
    console.log("shared swaps", win.__regionsState.swaps);
  })();
}

(async () => {
  // today's layout (two halves): Isengard 1, Fangorn 2, Helm's Deep 2, Edoras 1, Anorien 2, Dunharrow 2
  const today = [
    { level: 51, file: "I", at: W0, size: 1871704 }, { level: 37, file: "F", at: W0 + 2 * MB, size: 1502056 },
    { level: 46, file: "H", at: W0 + 2 * MB, size: 538680 }, { level: 108, file: "E", at: W0, size: 1249776 },
    { level: 90, file: "A", at: W0 + 2 * MB, size: 303348 }, { level: 32, file: "D", at: W0 + 2 * MB, size: 652376 },
  ];
  await run(today, [[51, 37], [37, 51], [51, 46], [46, 108], [108, 32], [32, 108], [108, 90]], "halves");
  // the Rohan hub plan: Westfold (118) in the bytes past Helm's Deep, Wold (119) between Edoras' end and 2 MB, Eastfold
  // (120) past Anorien
  const hub = today.concat([
    { level: 118, file: "WF", at: W0 + 0x290000, size: 0xF0000 },
    { level: 119, file: "WO", at: W0 + 0x140000, size: 0xC0000 },
    { level: 120, file: "EF", at: W0 + 0x250000, size: 0x130000 },
  ]);
  await run(hub, [[51, 118], [118, 46], [46, 118], [118, 108], [108, 119], [119, 37], [37, 119], [119, 120], [120, 90], [90, 120], [120, 108], [108, 32]], "ranges");
  await shared();
  console.log(fails ? fails + " FAILED" : "PASS");
  process.exit(fails ? 1 : 0);
})();
