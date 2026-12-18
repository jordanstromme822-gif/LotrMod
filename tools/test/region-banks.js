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
  console.log(fails ? fails + " FAILED" : "PASS");
  process.exit(fails ? 1 : 0);
})();
