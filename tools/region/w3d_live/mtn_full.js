// runs the Play Room's own mountain-layer drawing (copied out of mountain-layer.js) over the whole region as one frame
const fs = require('fs'), zlib = require('zlib');
const src = fs.readFileSync(process.argv[2], 'utf8');
const a = src.indexOf('let drawn = 0;'), b = src.indexOf('dbg.drawn = drawn;');
const body = src.slice(a, b);
const M = JSON.parse(fs.readFileSync('raw_meta.json')), O = JSON.parse(fs.readFileSync('mtn.json'));
const rd = (k) => new Uint8Array(fs.readFileSync('raw_' + k + '.bin'));
const PCr = rd('pc');
const bin = zlib.inflateSync(fs.readFileSync('../live/maps/x/M51data.wasm'));
const W8 = bin[4] | bin[5] << 8, H8 = bin[6] | bin[7] << 8, n = W8 * H8, al = new Uint8Array(bin.buffer.slice(bin.byteOffset + 8, bin.byteOffset + bin.length));
const RK = new Uint16Array(al.buffer, 0, n), GR = new Uint16Array(al.buffer, 2 * n, n), SH = al.subarray(4 * n, 5 * n);
const atl = (k, nn, rgba) => { const [w] = M[k], d = rd(k), out = new Uint8Array(nn * (rgba ? 256 : 64));
  for (let i = 0; i < nn; i++) for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { const s = (((i >> 6) * 8 + y) * w + (i & 63) * 8 + x) * 4;
    if (rgba) { const t = i * 256 + (y * 8 + x) * 4; out[t] = d[s]; out[t + 1] = d[s + 1]; out[t + 2] = d[s + 2]; out[t + 3] = d[s + 3]; } else out[i * 64 + y * 8 + x] = d[s] & 15; }
  return out; };
const rock = atl('rock', O.nRock, true), ground = atl('ground', O.nGround, false);
const plain = rd('plain'), [PW, PH] = M.plain, face = rd('face'), [FW, FH] = M.face, water = rd('water');
const RG = O.rows, w = M.W, h = M.H, off = 0, fx = 0, fy = 0;
const u8 = new Uint8Array(fs.readFileSync('raw_base.rgb'));
const ki = O.key[0] * 16 + O.key[1], k0 = PCr[ki * 3], k1 = PCr[ki * 3 + 1], k2 = PCr[ki * 3 + 2];
const f = new Function('u8,off,w,h,fx,fy,PC,tags,RK,GR,SH,W8,H8,rock,ground,plain,PW,PH,face,FW,FH,water,O,RG,k0,k1,k2,performance,dbg',
  body + '; return drawn;');
const t0 = Date.now();
const drawn = f(u8, off, w, h, fx, fy, PCr, null, RK, GR, SH, W8, H8, rock, ground, plain, PW, PH, face, FW, FH, water, O, RG, k0, k1, k2, { now: () => 0 }, {});
console.log('drawn', drawn, (Date.now() - t0) / 1000, 's');
fs.writeFileSync('raw_out.rgb', u8);
