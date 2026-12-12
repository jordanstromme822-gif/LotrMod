//@ module: 025-v255-isengard-s-mountains.js
//@ feature: v255 Isengard's mountains (tools/region/mountains.py): ridges grown from the game's own mountain levels, drawn over
//@ from: v295 page lines 7608-7906
//@ iwram: 0x3C00 0x4174 0x41B0 0x41F8
//@ ewram: 0x48000
//@ sets: __ambDbg __fangornSound __helmsSound __mountains __mountainsDbg __mtnView
//@ reads: __mp __preAudio __rotkLook __wideM
  // v255 Isengard's mountains (tools/region/mountains.py): ridges grown from the game's own mountain levels, drawn over
  // the game's picture wherever the map shows its 'key' tile (one colour no region tile uses). Heroes, enemies and
  // effects cover the key, so they stay in front of the rock. The map spot under each mountain spot is blocked.
  // Works in 1-player, P2 and online (all draw through WideHost). Data: maps/x/M51.bin (zlib), rock and ground atlases.
  // v298 (Helm's Deep): one mountain layer per region, each drawn only while its own level is shown (tools/page/mountains.py
  // sets a region's entry from tools/region/mountains.py's output). Isengard's layer keeps its drop, flood and sound.
  const MTN_LAYERS = [
    {"bin":"maps/x/M51data.wasm?v=293","rock":"maps/x/M51r.png?v=293","ground":"maps/x/M51g.png?v=293","nRock":4891,"nGround":385,"rows":[0,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,7,7,7,7,7,7,7,7,12,7,7,7,7,7,7,7,7,7,12,12,7,7,7,7,7,7,12,12,7,7,7,7,7,7,7,7,7,7,7,12,12,12,12,12,12,12,12,12,12,12,12,12,12,9,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,7,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,7,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,9,12,12,12,12,12,12,12,12,12,12,12,9,9,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,8,12,12,12,12,12,12,9,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,12,7,7,15,9,9,8,9,9,9,9,9,9,9,9,9,8,9,9,9,9,9,9,9,9,15,9,9,9,15,15,9,9,12,15,8,9,9,9,9,9,9,9,9,9,9,9,9,9,7,9,9,9,9,7,12,7,12,15,15,15,15,15,15,15,15,15,15,15,9,12,9,7,7,7,9,9,7,9,7,9,7,7,9,7,7,9,9,7,7,9,9,9,9,7,12,12,12,12,12,12,12,12,12,12,12,12,9,9,9,12,12,8,9,9,9,15,15,15,15,15,15,15,15,15,15,15,7,12,15,15,15,15,12,12,9,9,12,12,12,12,15,12,7,7,7,15,15,15,15,15,12,15,12,12,12,12,12,12,12,12,9,12,12,12,12,9,15],"key":[8,1],"shade":0.35,"level":51,"plain":"maps/x/M51p.png?v=272","face":"maps/x/M51f.png?v=272","plainY":7400,"water":"maps/x/M51w.png?v=272","vents":[[6204,10732],[6116,10844],[5836,10788],[5620,10860],[4676,13188],[4476,13020],[4708,13340],[4692,13548],[4332,13036],[4612,13060],[3828,13052],[3524,13364],[3516,13220],[3508,13828],[3588,13068],[3492,13676],[3788,13364],[3580,13500],[4004,13412],[4372,13572],[4012,13732],[4012,13588],[4660,13812],[4444,13804],[3708,13828],[4864,9770,1],[4920,9794],[4984,9850],[5144,10082,1],[5055,10122],[5073,10138],[5168,10202],[4408,15770,1],[4620,7024,2]],"wolves":[[1804,3004],[1844,3020],[1764,3028],[1812,2964],[5604,2804],[5644,2820],[5564,2828],[5612,2764],[1604,7604],[1644,7620],[1564,7628],[1612,7564],[2604,10604],[2644,10620],[2564,10628],[2612,10564]]},
    {"bin":"maps/x/M46data.wasm?v=300","rock":"maps/x/M46r.png?v=300","ground":"maps/x/M46g.png?v=300","nRock":3062,"nGround":191,"rows":[0,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,11,8,10,10,10,10,10,10,10,10,10,10,10,10,10,11,10,10,10,10,10,10,10,10,11,10,10,10,10,10,10,10,10,10,10,11,14,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,8,10,11,10,10,10,10,10,10,10,10,11,10,10,14,8,10,10,10,10,10,11,11,14,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11,11],"key":[13,9],"shade":0.35,"level":46,"ambience":false,"vents":[[4650,4090,1],[4600,4170,1],[1522,3386,1],[1602,3446,1],[3896,2558,1]]},
    {"bin":"maps/x/M108data.wasm?v=311","rock":"maps/x/M108r.png?v=311","ground":"maps/x/M108g.png?v=311","nRock":1995,"nGround":689,"rows":[0,8,8,8,8,8,8,8,8,8,8,8,8,8,5,9,9,8,8,8,8,8,8,8,5,8,8,8,8,8,9,5,8,8,8,9,8,8,8,8,4,8,9,8,5,5,8,8,8,8,8,9,9,9,9,5,5,5,9,8,9,5,5,9,8,5,9,9,9,9,9,9,8,8,8,8,10,5,5,5,5,5,9,5,5,9,5,10,9,5,5,8,9,5,9,9,5,5,8,5,5,5,10,5,9,9,9,9,5,5,5,9,9,9,5,9,9,9,9,9,9,5,9,5,5,5,5,5,5,5,5,5,9,9,8,9,9,9,5,8,9,5,5,5,5,9,8,5,9,5,5,5,9,8,9,5,8,5,8,5,9,8,9,9,9,5,9,9,10,9,9,9,5,5,9,9,9,8,8,5,5,5,9,5,9,9,9,9,9,9,5,9,5,5,9,9,5,5,9,8,5,5,5,5,5,8,9,5,9,9,9,9,8,5,8,5,9,9,9,5,8,5,8,5,5,5,5,9,9,9,5,5,5,8,8,5,5,5,5,8,9,5,5,5,5,9,5,5,9,9,9,9,9,8,9,9,8,9,9,9,5,9,9,9,5,9,5,5,9,10,5,5,9,9,9,9,5,5,8,8,10,5,5,9,4,9,5,10,8,9,8,9,9,9,10,8,9,9,9,10,9,9,9,5,5,5,9,10,10,9,9,5,5,5,8,10,9,9,9,9,9,9,5,5,9,5,9,5,5,5,8,5,9,5,5,9,5,9,9,9,10,9,9,5,9,5,5,5,9,5,5,9,5,5,8,9,9,5,5,9,5,5,9,9,5,9,5,9,9,9,5,9,5,5,10,5,5,8,9,5,5,9,9,8,5,9,5,5,5,5,9,8,8,8,5,5,5,9,5,5,5,5,5,5,9,9,9,5,8,5,5,5,5,9,9,5,5,5,5,9,5,10,9,9,5,8,5,5,5,10,9,9,5,9,5,5,8,5,8,5,5,5,9,9,9,5,8,5,5,5,5,5,5,10,10,9,5,10,0,5,8,8,9,8,5,5,9,5,5,5,5,8,5,8,9,5,9,5,5,5,5,8,8,8,9,10,10,5,10,8,10,5,8,10,5,5,5,8,9,5,9,5,5,10,8,5,5,9,5,8,9,8,9,10,5,5,12,8,5,5,5,5,8,5,5,8,10,5,5,10,5,5,8,8,10,5,5,5,5,8,9,8,5,5,8,5,5,8,5,5,8,8,8,8,5,10,8,8,8,5,5,10,9,5,5,10,5,8,8,8,5,8,9,5,8,5,8,5,9,8,5,5,8,5,5,5,5,5,15,8,5,5,10,5,5,5,5,8,8,8,8,9,10,5,5,5,9,10,8,5,5,5,8,5,5,5,5,5,5,10,10,5,5,5,9,5,4,6,10,5,5,10,5,8,5,5,5,5,5,5,10,10,10,5,8,8,8,5,5,9,5,5,8,5,8,5,10,8,8,5,5,5,10,5,5,5,5,10,5,5,10,9,5,5,5,5,5,5,10,8,10,10,5,5,4,5,8,5,10],"key":[7,8],"shade":0.35,"level":108,"ambience":false,"also":[109,113],"water":"maps/x/M108w.png?v=311","wtone":[1.0,0.7]},
    {"bin":"maps/x/M32data.wasm?v=307","rock":"maps/x/M32r.png?v=307","ground":"maps/x/M32g.png?v=307","nRock":1913,"nGround":1159,"rows":[0,8,8,8,8,3,7,8,8,3,7,8,8,7,3,8,6,3,8,3,3,3,7,3,3,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,7,3,3,3,3,8,8,8,8,8,8,8,8,8,8,8,8,6,8,8,3,7,8,8,8,3,3,6,8,8,8,6,8,8,8,8,10,10,8,7,3,8,8,8,3,8,8,8,8,8,7,3,3,8,8,8,8,8,8,8,8,3,3,8,3,3,3,3,7,7,8,8,8,8,8,3,7,3,8,7,8,3,8,8,8,3,7,7,8,8,8,3,8,8,8,8,8,8,3,3,3,7,8,3,8,3,3,8,8,8,8,7,3,8,7,3,8,14,7,8,8,8,3,8,8,3,8,8,3,8,8,8,3,14,14,8,3,3,8,8,3,8,8,3,3,8,8,3,3,8,3,8,3,8,8,8,8,8,7,7,8,8,8,8,8,8,7,8,8,8,8,3,3,8,8,8,8,8,3,3,8,3,7,8,8,8,3,3,7,8,8,8,3,3,8,8,8,8,8,8,7,8,8,8,3,8,8,8,8,7,8,8,7,8,3,8,8,8,8,8,8,8,8,8,8,3,8,8,8,8,8,7,3,3,3,7,7,3,8,8,8,8,7,8,7,7,7,7,8,8,8,8,3,7,3,8,6,8,8,8,8,7,8,8,8,7,8,8,8,3,8,3,8,3,8,8,8,8,8,3,3,8,8,7,3,8,8,8,8,3,7,8,8,8,8,6,8,7,7,8,8,8,8,8,7,8,8,7,7,7,8,8,8,3,8,8,3,8,8,8,8,8,8,8,8,8,7,3,7,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,7,8,8,3,8,3,7,8,8,8,3,3,8,3,8,8,8,8,8,8,8,3,8,7,8,7,8,8,8,7,3,7,8,8,8,8,8,8,8,3,3,8,8,7,8,8,8,7,7,10,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,8,7,3,8,8,7,8,8,3,8,8,8,7,8,7,8,8,3,8,8,8,8,8,8,8,8,8,8,8,7,8,3,8,8,10,8,7,8,8,7,8,8,8,13,13,13,8,8,8,8,8,8,8,3,3,3,3,8,7,7,3,7,8,8,8,7,8,3,7,8,8,7,8,7,8,3,8,7,7,8,8,8,8,7,8,7,8,8,8,3,7,8,3,8,8,3,8,8,7,8,3,8,8,8,8,8,8,8,8,8,3,8,8,7,8,8,7,8,8,8,8,3,8,3,3,7,8,8,8,8,8,8,8,8,7,8,8,8,7,8,8,8,7,8,3,8,8,3,8,8,8,3,7,8,7,8,8,8,8,14,3,8,8,7,7,8,8,8,8,8,8,8,8,7,8,8,8,3,3,7,8,8,8,7,7,8,8,3,8,3,8,8,8,7,8,3,8,7,7,8,8,8,8,8,7,8,8,8,8,8,8,8,7,7,8,8,7,14,8,6,7,7,8,8,8,8,8,7,8,8,8,8,3,3,8,8,3,8,8,8,3,8,8,8,8,7,8,3,8,10,8,8,8,8,7,8,8,8,8,8,7,8,7,8,7,8,8,8,8,3,8,8,7,8,7,8,7,14,8,3,3,7,8,8,8,7,8,8,8,8,13,13,8,8,8,7,8,8,8,3,3,8,3,8,8,8,8,8,3,14,8,7,8,3,8,8,7,8,8,8,7,8,3,13,8,8,3,7,8,7,3,8,8,7,8,8,8,8,8,8,8,7,8,8,8,8,8,8,8,7,7,8,7,7,8,8,8,8,3,7,8,8,8,3,3,8,8,8,7,14,8,3,8,7,8,8,8,7,7,8,3,8,7,8,8,8,3,3,7,7,8,8,8,8,8,8,8,8,8,8,8,8,7,8,3,8,8,8,8,8,8,8,8,3,8,8,8,3,8,3,8,7,14,8,8,3,8,3,8,8,7,8,3,7,7,13,8,7,8,7,8,7,8,8,8,8,8,8,3,8,8,8,10,7,8,7,8,8,8,3,3,3,3,3,3,3,3,7,7,5,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,7,6,3,3,3,3,3,3,3,8,7,7,6,3,8,3,3,8,7,7,8,8,6,3,8,8,3,3,7,8,7,3,7,12,8,7,7,12,12,12,12,12,12,12,12,13,13,12,12,12,12,12,12,12,12,12,12,7,12,12,12,12,12,12,8,7,7,7,8,7,8,6,13,13,13,13,13,0,7,7,7,7,8,7,7,12,12,7,3,7,7,12,12,12,13,7,7,12,12,12,12,12,12,7,3,3,7,7,12,12,12,7,13,12,12,7,7,7,7,7,7,3,7,7,7,7,13,7,12,7,13,12,12,7,6,7,12,12,12,12,7,12,12,12,12,7,7,7,3,7,7,13,7,7,13,7,7,7,7,7,7,7,7,8,7,7,7,8,7,3,3,8,8,8,7,8,3,7,7,8,8,8,7,8,8,7,8,8,8,3,8,8,8,8,8,8,8,8,7,7,8,8,3,8,7,8,3,8,7,7,8,3,8,7,7,8,3],"key":[11,2],"shade":0.35,"level":32,"ambience":false,"also":[31],"water":"maps/x/M32w.png?v=307","wtone":[1.0,0.7]},
    {"bin":"maps/x/M23data.wasm?v=309","rock":"maps/x/M23r.png?v=309","ground":"maps/x/M23g.png?v=309","nRock":1793,"nGround":403,"rows":[0,11,11,11,14,11,14,11,11,11,8,11,14,11,8,14,11,11,11,11,11,11,14,8,11,11,11,11,8,8,11,14,14,11,11,8,11,9,14,11,11,8,11,14,14,8,11,11,11,11,14,14,14,8,14,8,11,14,11,14,11,14,14,11,11,11,11,11,14,14,14,8,14,8,8,8,11,8,11,14,9,14,8,11,11,8,14,14,14,14,14,8,14,11,14,14,11,8,11,11,14,14,11,8,11,8,14,14,14,8,14,14,11,14,14,14,14,14,14,8,11,14,11,11,11,11,8,14,11,14,8,14,11,14,11,14,11,11,8,14,8,11,11,14,11,11,11,11,14,11,11,11,14,11,11,14,14,11,14,8,14,14,11,11,8,14,11,14,8,11,8,8,14,14,14,14,11,11,11,14,14,11,11,11,14,14,11,8,14,8,14,14,8,14,14,14,8,8,14,11,14,14,8,3,14,11,14,8,14,14,11,14,14,14,14,11,8,11,14,14,11,14,8,11,14,14,8,11,14,8,14,8,14,14,8,8,8,8,8,11,14,11,14,11,14,14,11,11,14,14,11,14,14,14,14,14,14,14,14,8,11,14,14,14,14,11,14,8,11,11,14,8,11,11,14,14,8,11,14,11,3,14,14,14,11,14,11,14,14,14,8,11,11,14,14,11,11,14,14,8,14,11,8,8,14,11,14,14,14,14,14,14,11,14,14,14,14,14,14,14,14,14,11,8,14,11,11,11,14,14,8,14,14,8,14,14,14,11,14,11,14,14,8,14,11,14,8,14,11,11,11,11,11,14,8,14,14,14,14,14,14,14,11,14,14,14,14,11,14,14,11,14,14,11,14,11,14,11,14,11,14,14,14,11,14,14,14,11,11,8,8,14,14,11,14,14,11,14,11,14,14,11,14],"key":[4,1],"shade":0.35,"level":23,"ambience":false,"water":"maps/x/M23w.png?v=309"},
    {"bin":"maps/x/M90data.wasm?v=312","rock":"maps/x/M90r.png?v=312","ground":"maps/x/M90g.png?v=312","nRock":1657,"nGround":31,"rows":[0,14,14,14,14,14,14,14,14,14,9,14,15,14,14,14,9,9,14,5,9,9,14,13,9,14,14,14,13,5,13],"key":[7,3],"shade":0.35,"level":90,"ambience":false,"also":[91]},
    {"bin":"maps/x/M103data.wasm?v=313","rock":"maps/x/M103r.png?v=313","ground":"maps/x/M103g.png?v=313","nRock":3527,"nGround":165,"rows":[0,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,4,14,14,14,14,14,14,14,14,14,14,4,14,14,14,14,14,4,14,4,4,14,14,14,14,14,14,14,14,14,4,14,4,4,14,14,14,14,14,14,14,14,14,14,14,9,14,9,14,14,14,14,14,14,14,14,14,14,14,14,14,14,9,14,14,14,9,14,9,9,14,14,14,14,14,14,14,14,14,14,14,9,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,9,14,14,14,14,14,14,14,14,9,14,14,14,14,9,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,9,14,14,14,14,14,14,14,9,14,14,14,14],"key":[7,3],"shade":0.35,"level":103,"ambience":false,"also":[105,100,107]},
    {"bin":"maps/x/M97data.wasm?v=319","rock":"maps/x/M97r.png?v=319","ground":"maps/x/M97g.png?v=319","nRock":3428,"nGround":734,"rows":[0,4,4,4,4,4,4,14,6,14,14,4,4,4,4,4,4,4,14,4,4,4,14,14,14,14,14,14,4,4,14,14,14,4,14,4,14,14,14,14,14,4,4,14,4,4,14,14,14,14,14,6,4,14,14,4,4,14,4,4,6,6,14,4,14,14,14,5,14,14,4,4,14,4,4,14,14,6,14,14,4,4,14,4,14,6,4,4,14,14,4,14,14,14,4,4,14,14,14,14,14,14,14,14,5,4,14,4,9,14,14,4,3,4,6,14,14,14,14,4,6,14,14,4,14,14,14,4,4,4,14,14,6,4,14,14,14,14,14,6,14,14,6,14,14,14,14,14,5,6,14,14,14,3,5,14,15,14,6,6,4,14,14,4,14,4,14,14,14,3,14,4,14,14,9,14,4,14,14,14,6,4,14,9,4,14,14,14,14,14,14,5,5,4,14,14,14,14,14,14,14,14,9,14,14,14,4,14,3,5,15,14,6,14,5,14,4,14,6,14,6,4,14,14,14,6,4,5,6,14,6,14,3,14,14,4,14,14,14,14,4,14,14,14,14,4,14,4,14,4,6,14,14,14,14,6,14,4,14,14,14,9,6,14,14,14,4,3,14,6,6,14,14,6,14,14,14,4,4,4,3,14,14,14,14,4,14,14,6,14,14,4,9,14,14,6,14,5,4,14,4,14,14,14,6,6,4,14,14,6,14,14,14,14,6,5,4,6,14,14,14,14,6,14,14,4,4,14,14,4,14,14,14,14,14,6,14,6,14,6,14,3,3,3,4,5,14,9,14,4,14,6,14,14,6,14,4,14,6,5,6,14,14,14,14,6,14,14,14,5,14,6,14,4,6,14,14,14,14,5,9,14,4,5,4,14,14,14,3,14,4,6,14,14,14,14,14,6,14,6,6,14,14,4,14,4,14,14,14,14,5,4,14,14,6,3,5,14,14,14,14,4,14,6,3,4,14,6,4,4,6,14,14,6,14,14,14,4,14,14,4,4,14,14,14,14,14,14,14,4,14,14,14,9,14,4,3,4,14,14,5,9,14,3,14,3,14,14,14,14,5,6,14,14,4,4,6,4,9,4,14,6,14,14,4,5,14,4,14,14,5,14,14,14,5,14,14,14,5,4,13,3,4,3,3,14,6,5,14,14,14,14,14,3,14,9,9,14,4,14,14,5,4,14,3,14,14,14,14,14,14,14,4,14,6,14,4,14,14,14,14,14,4,14,9,6,4,5,14,14,14,4,4,4,14,14,14,13,14,4,3,4,14,6,13,14,4,14,14,4,5,14,14,9,5,13,3,14,14,14,14,14,14,9,9,5,14,6,6,4,5,14,14,14,3,6,4,3,4,6,14,14,6,14,14,14,5,14,14,6,5,9,13,9,4,3,14,4,14,6,6,6,6,14,3,6,4,14,14,5,14,4,3,14,9,14,4,14,3,3,4,9,4,5,14,4,14,14,14,14,5,3,14,14,4,14,5,6,6,13,4,14,14,4,14,14,14,14,14,14,10,9,3,9,6,5,4,14,4,13,4,14,9,9,6,4,5,14,4,4,14,4,6,4,13,9,14,5,9,5,5,14,14,14,14,14,14,3,3,14,14,6,5,14,14,5,5,14,4,3,14,4,14,14,5,4,5,4,6,14,5,14,5,14],"key":[8,1],"shade":0.35,"level":97,"ambience":false,"also":[93,95,94,96,98]},
    {"bin":"maps/x/M99data.wasm?v=315","rock":"maps/x/M99r.png?v=315","ground":"maps/x/M99g.png?v=315","nRock":3190,"nGround":609,"rows":[0,14,14,14,14,5,5,5,5,14,14,14,14,14,14,14,14,5,5,5,5,14,14,14,14,14,14,14,14,14,4,14,14,14,14,14,5,5,14,14,14,14,14,14,14,5,5,5,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,5,5,5,5,5,5,14,14,14,14,14,4,14,14,14,14,14,14,5,5,5,5,4,5,5,5,5,5,5,5,14,14,4,4,14,14,14,14,5,5,14,14,14,14,14,14,4,14,4,14,14,14,14,5,14,4,5,14,4,14,4,14,4,4,14,14,14,4,14,14,5,5,5,4,14,14,14,14,14,4,4,14,14,14,5,14,14,14,14,14,14,14,14,14,14,14,14,14,5,14,14,14,14,14,14,14,14,14,14,14,14,14,4,14,14,14,14,14,14,5,4,14,4,14,4,14,14,14,14,14,14,14,4,4,4,14,14,14,14,14,14,14,4,4,14,14,14,4,14,14,4,4,14,14,14,14,14,14,14,14,14,5,14,14,14,4,14,4,14,14,14,14,14,15,14,14,14,14,14,4,14,14,14,14,4,5,4,14,14,14,14,14,14,14,5,14,14,14,14,4,14,14,14,14,14,14,14,14,14,9,14,14,14,4,14,14,5,4,14,14,14,14,14,14,14,14,14,14,4,14,14,14,14,14,14,4,14,14,14,14,14,14,14,14,4,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,5,14,14,14,4,5,14,14,14,14,14,14,14,14,14,4,14,14,4,14,14,4,14,14,14,14,14,14,14,14,4,14,14,14,14,14,4,14,4,14,14,14,14,14,5,4,4,5,14,14,14,14,14,14,14,4,14,14,4,4,4,14,14,4,14,14,14,14,5,14,14,14,14,14,14,14,14,14,4,4,4,14,4,14,5,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,4,9,4,14,14,14,4,4,14,14,14,14,14,14,14,14,14,14,4,14,4,14,14,14,14,14,14,14,14,14,14,14,14,14,4,14,4,4,14,14,14,14,14,4,14,14,14,14,14,4,14,14,14,4,14,14,14,14,14,14,14,14,14,14,14,4,14,4,4,14,14,14,14,14,4,14,14,14,4,4,14,14,14,14,14,14,4,14,9,14,4,4,4,14,4,4,14,4,14,14,14,14,14,14,14,14,14,14,14,14,4,14,9,14,14,4,14,14,14,14,14,4,4,14,14,14,14,14,14,14,14,14,4,5,14,14,14,14,14,14,14,9,14,14,14,14,14,14,14,4,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,14,9,14,4,14,14,4,14,14,9,14,5,14,14,14,14,14],"key":[7,9],"shade":0.35,"level":99,"ambience":false,"also":[101,104,106]},
    {"bin":"maps/x/M69data.wasm?v=316","rock":"maps/x/M69r.png?v=316","ground":"maps/x/M69g.png?v=316","nRock":3357,"nGround":83,"rows":[0,15,15,15,15,15,15,15,15,15,15,15,14,5,15,14,15,5,5,15,15,15,5,5,5,5,5,5,0,5,5,5,15,5,5,15,5,5,5,3,5,3,15,5,15,3,14,15,5,5,12,12,12,12,12,15,5,5,5,3,15,15,12,12,12,12,12,12,12,12,12,5,5,15,15,5,5,5,5,5,5,5,15],"key":[6,2],"shade":0.35,"level":69,"ambience":false,"also":[73,72,71]},
    {"bin":"maps/x/M2data.wasm?v=317","rock":"maps/x/M2r.png?v=317","ground":"maps/x/M2g.png?v=317","nRock":1877,"nGround":505,"rows":[0,10,10,3,3,3,3,3,10,3,3,3,10,3,3,3,3,3,3,10,3,3,3,3,3,3,3,10,3,10,10,10,3,3,10,3,3,3,3,3,10,3,10,10,3,3,3,3,3,10,3,9,10,10,3,10,10,10,10,10,3,3,3,10,10,3,3,3,10,9,10,10,3,10,10,10,10,10,3,10,10,10,7,10,10,10,10,10,10,3,10,3,10,10,10,10,10,10,10,10,3,3,10,10,3,10,10,10,3,10,10,10,10,10,10,10,10,10,10,10,10,10,10,3,9,10,10,10,10,3,10,10,9,3,10,10,10,3,3,9,3,9,9,10,10,14,9,9,9,10,9,3,3,10,3,10,3,10,9,9,10,9,10,10,9,3,15,10,10,10,9,10,10,10,10,10,10,10,10,9,3,3,10,3,10,10,10,10,10,10,9,10,3,10,10,3,10,10,10,3,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,15,15,9,3,10,10,12,10,10,10,3,10,3,10,10,10,10,10,10,10,10,3,10,10,10,3,10,9,10,10,10,10,10,10,10,10,3,3,10,3,3,10,10,10,10,10,10,3,10,10,10,3,10,10,10,9,3,3,10,10,10,3,10,10,3,10,10,10,10,3,3,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,0,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,3,14,3,10,15,3,10,10,3,10,10,10,10,3,10,10,10,10,3,3,14,10,3,10,10,3,10,3,3,3,3,10,3,10,3,10,10,10,10,10,3,10,10,10,3,10,10,10,10,10,10,10,10,10,3,10,3,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,3,10,10,10,10,3,10,10,10,10,10,10,10,10,3,15,3,10,10,3,10,10,10,10,10,10,10,10,10,10,10,14,10,10,3,10,10,10,3,3,10,10,10,10,10,10,10,10,10,10,10,10,10,10,10,9,10,10,10,10,10,10,10,10,10,12,9,3,10,10,3,10,10,10,10,3,3,10,10,10,3,10,10,10,10,10,3,10,3,10,10,10,10,12,10,10,10,10,10,10,10,3,9,10,10,10,10],"key":[11,10],"shade":0.35,"level":2,"ambience":false,"also":[3,1],"water":"maps/x/M2w.png?v=317","wtone":[1.0,1.0]},
    {"bin":"maps/x/M123data.wasm?v=319","rock":"maps/x/M123r.png?v=319","ground":"maps/x/M123g.png?v=319","nRock":2038,"nGround":183,"rows":[0,13,13,13,13,13,13,13,13,13,13,13,13,13,13,13,13,14,13,13,13,13,13,13,13,3,3,5,5,5,5,9,13,13,5,5,5,5,5,9,5,5,5,5,13,13,13,13,13,13,13,13,13,13,13,13,13,13,13,13,3,3,3,3,13,3,13,3,13,13,13,13,3,5,13,13,5,5,13,13,13,13,9,3,13,5,5,5,5,5,3,3,13,3,5,13,9,13,3,3,8,13,5,9,13,13,5,3,5,8,9,13,3,3,5,13,5,9,5,3,13,3,3,13,5,3,3,5,3,8,3,3,9,9,5,9,3,13,13,3,5,3,3,3,3,3,13,3,13,13,3,3,3,3,13,5,5,13,13,13,5,3,3,13,13,13,13,3,3,3,3,3,13,8,3,5,9,13,13,5,13,3,13],"key":[7,12],"shade":0.2,"level":123,"ambience":false,"also":[128,125,124]},
    {"bin":"maps/x/M75data.wasm?v=321","rock":"maps/x/M75r.png?v=321","ground":"maps/x/M75g.png?v=321","nRock":2065,"nGround":238,"rows":[0,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4],"key":[7,12],"shade":0.2,"level":75,"ambience":false,"also":[79,74]},
    {"bin":"maps/x/M7data.wasm?v=322","rock":"maps/x/M7r.png?v=322","ground":"maps/x/M7g.png?v=322","nRock":2066,"nGround":202,"rows":[0,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,5,4,4,4,4,4,4,4,4,4,5,4,4,4,4,5,4,4,4,4,4,4,4,4,5,4,4,4,4,4,4,4,4,4,5,4,4,5,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,3,3,3,3,4,4,4,4,4,4,3,4,4,4,4,3,3,3,4,4,4,4,4,3,3,3,3,3,4,4,3,3,3,3,3,4,4,3,4,3,3,3,3,3,3,3,3,3,3,3,3,3,3,5,5,7,0,0,0,3,3,4,4,3,7,7,4],"key":[7,12],"shade":0.2,"level":7,"ambience":false,"also":[12,10,13]},
    {"bin":"maps/x/M40data.wasm?v=322","rock":"maps/x/M40r.png?v=322","ground":"maps/x/M40g.png?v=322","nRock":1981,"nGround":187,"rows":[0,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,10,15,15,15,15,15,10,10,10,15,15,15,15,15,10,15,10,10,15,10,10,15,10,10,15,10,10,10,15,10,15,15,15,15,15,15,15,15,15,15],"key":[7,12],"shade":0.2,"level":40,"ambience":false,"also":[42]},
  ];
  const mtnDraws = [];
  window.__mountains = (u8, off, w, h) => { for (const d of mtnDraws) d(u8, off, w, h); };
  for (const O of MTN_LAYERS) (() => {
    let RK = null, GR = null, SH = null, W8 = 0, H8 = 0, rock = null, ground = null, plain = null, PW = 0, PH = 0, face = null, FW = 0, FH = 0, last = [0, 0], miss = 0, dbg = {};
    const img = (url, cb) => { try { const im = new Image(); im.onload = () => { try { const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const x = c.getContext("2d"); x.drawImage(im, 0, 0); cb(x.getImageData(0, 0, im.width, im.height).data, im.width); } catch (e) {} }; im.src = url; } catch (e) {} };
    // atlases: 8x8 tiles in rows of 64; tile i -> flat arrays (rock: rgba 256 bytes, ground: 64 palette indices)
    img(O.rock, (d, w) => { const n = O.nRock, a = new Uint8Array(n * 256);
      for (let i = 0; i < n; i++) for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { const s = (((i >> 6) * 8 + y) * w + (i & 63) * 8 + x) * 4, t = i * 256 + (y * 8 + x) * 4; a[t] = d[s]; a[t + 1] = d[s + 1]; a[t + 2] = d[s + 2]; a[t + 3] = d[s + 3]; }
      rock = a; });
    img(O.ground, (d, w) => { const n = O.nGround, a = new Uint8Array(n * 64);
      for (let i = 0; i < n; i++) for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) a[i * 64 + y * 8 + x] = d[(((i >> 6) * 8 + y) * w + (i & 63) * 8 + x) * 4] & 15;
      ground = a; });
    // v257 the drop (tools/region/drop.py): ground 0xFFFF spots show the far valley below, scrolled at half speed, with the
    // earth bank hung under the edge (shade = drop spots above, 255 none)
    if (O.plain) img(O.plain, (d, w) => { PW = w; PH = d.length / 4 / w; plain = d; });
    if (O.face) img(O.face, (d, w) => { FW = w; FH = d.length / 4 / w; face = d; });
    // the flood (tools/region/water.py): ground 0xFFFE spots are Isengard's drowned pits and pools, the game's own 32 px
    // water scrolled along its ripples with passing glints; steam rises from O.vents
    let water = null; if (O.water) img(O.water, (d) => { water = d; });
    (async () => { try {
      const r = await fetch(O.bin); const ds = r.body.pipeThrough(new DecompressionStream("deflate"));
      const b = new Uint8Array(await new Response(ds).arrayBuffer());
      if (b[0] !== 77 || b[1] !== 84 || b[2] !== 78 || b[3] !== 49) return;
      W8 = b[4] | b[5] << 8; H8 = b[6] | b[7] << 8; const n = W8 * H8;
      const al = new Uint8Array(b.buffer.slice(8)); RK = new Uint16Array(al.buffer, 0, n); GR = new Uint16Array(al.buffer, 2 * n, n); SH = al.subarray(4 * n, 5 * n);
    } catch (e) { dbg.err = String(e); } })();
    const RG = O.rows;
    const conv = (c) => [(c & 31) << 3 | (c & 31) >> 2, (c >> 5 & 31) << 3 | (c >> 5 & 31) >> 2, (c >> 10 & 31) << 3 | (c >> 10 & 31) >> 2];
    const dbgO = { info: () => Object.assign({ data: !!RK, rock: !!rock, ground: !!ground, plain: !!plain, face: !!face, last, miss }, dbg) }; (window.__mountainsDbgs = window.__mountainsDbgs || {})[O.level] = dbgO; if (O.level === 51) window.__mountainsDbg = dbgO;
    mtnDraws.push((u8, off, w, h) => {
      const M = window.__wideM; if (!M || !RK || !rock || !ground || (O.plain && (!plain || !face)) || (O.water && !water) || !M._rotk_iwram || !M._rotk_ewram || w < 240 || h < 160) return;
      // the shown game: online = this page's player, otherwise game 0; 2-player engines keep the palette RAM 0x48000
      // after the game's EWRAM (rotk_pal only knows the 1-player game)
      const mp = window.__mp, link = !!(M._rotk_link_on && M._rotk_link_on()), on = !!(mp && mp.online && mp.ewram);
      const H8b = M.HEAPU8, iw = on ? mp.iwram() : M._rotk_iwram(), ew0 = on ? mp.ewram() : M._rotk_ewram();
      const r32 = (a) => (H8b[iw + a] | H8b[iw + a + 1] << 8 | H8b[iw + a + 2] << 16 | H8b[iw + a + 3] << 24);
      if (!(H8b[iw + 0x4174] === O.level || (O.also && O.also.includes(H8b[iw + 0x4174]))) || r32(0x41B0) !== 1) return;   // 'also': the other slots that load the region (Edoras: 109, 113)
      const pa = link || on || !M._rotk_pal ? ew0 + 0x48000 : M._rotk_pal();
      if (pa & 1) return;
      const pal = new Uint16Array(H8b.buffer, pa, 256);
      const K = conv(pal[O.key[0] * 16 + O.key[1]]), k0 = K[0], k1 = K[1], k2 = K[2];
      const isKey = (x, y) => { const k = off + (y * w + x) * 3; return u8[k] === k0 && u8[k + 1] === k1 && u8[k + 2] === k2; };
      const ex = r32(0x20F8) - ((w - 240) >> 1), ey = r32(0x20FC) - ((h - 160) >> 1);   // camera (0x030020F8/FC, as the hit effects use): level px of the picture's (0, 0)
      window.__mtnView = { x: ex + (w >> 1), y: ey + (h >> 1), t: performance.now(), level: O.level };   // the ambience's listener
      const inM = (px, py) => { const sx = px >> 3, sy = py >> 3; return sx >= 0 && sy >= 0 && sx < W8 && sy < H8 && GR[sy * W8 + sx] !== 0; };
      // samples: every 6th pixel on a coarse grid; does the picture's key agree with the map's mountain spots?
      const S = []; let anyKey = false, anyM = false;
      for (let y = 3; y < h; y += 9) for (let x = 2; x < w; x += 9) { const kk = isKey(x, y); S.push(x, y, kk ? 1 : 0); if (kk) anyKey = true; }
      for (let y = -16; y < h + 16 && !anyM; y += 8) for (let x = -16; x < w + 16; x += 8) if (inM(ex + x, ey + y)) { anyM = true; break; }
      if (!anyKey && !anyM) return;
      // holes = key showing where the layer would draw no mountain (black on screen). Mountain spots without the key are
      // fine (a hero, an enemy or the 2-player HUD in front) and only break ties.
      const holes = (fx, fy) => { let b = 0; for (let i = 0; i < S.length; i += 3) if (S[i + 2] && !inM(fx + S[i], fy + S[i + 1])) b++; return b; };
      const cover = (fx, fy) => { let b = 0; for (let i = 0; i < S.length; i += 3) if (!S[i + 2] && inM(fx + S[i], fy + S[i + 1])) b++; return b; };
      // the camera is usually exact; while scrolling the picture can lag it a little: then the last offset and their
      // neighbours, the whole +-12 square only if none fits
      let bx = 0, by = 0, best = holes(ex, ey) * 1e4;
      if (best > 0) {
        best += cover(ex, ey);
        const tryAt = (dx, dy) => { const hh = holes(ex + dx, ey + dy); if (hh * 1e4 > best) return; const s = hh * 1e4 + cover(ex + dx, ey + dy); if (s < best) { best = s; bx = dx; by = dy; } };
        tryAt(last[0], last[1]);
        for (const [cx, cy] of [[0, 0], [last[0], last[1]]]) for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) tryAt(cx + dx, cy + dy);
        if (best >= 1e4) { for (let dy = -12; dy <= 12; dy++) for (let dx = -12; dx <= 12; dx++) tryAt(dx, dy); if (best >= 1e4) miss++; }
      }
      last = [bx, by];
      const fx = ex + bx, fy = ey + by; dbg = { best, bx, by, ex, ey, w, h, K: [k0, k1, k2] };
      let tags = null; try { const sp = M._rotk_skin_slot ? M._rotk_skin_slot(window.GbrHost.front) : 0; if (sp) tags = new Uint32Array(M.HEAPU8.buffer, sp, w * h); } catch (e) {}
      const PC = new Uint8Array(768); for (let i = 0; i < 256; i++) { const c = conv(pal[i]); PC[i * 3] = c[0]; PC[i * 3 + 1] = c[1]; PC[i * 3 + 2] = c[2]; }
      let drawn = 0;
      const now = performance.now() / 1000, wx = Math.floor(now * 6), wy = -Math.floor(now * 6), wt = Math.floor(now * 4);   // ripples run down-left like the source's
      const pu = ((fx >> 1) % PW + PW) % PW, pv = (((fy >> 1) - (O.plainY || 0)) % PH + PH) % PH;
      let KM = null;   // the picture's key pixels before this frame's drawing (the shore looks past them)
      const keyAt = (qx, qy) => { if (!KM) { KM = new Uint8Array(w * h); for (let j = 0, k = off; j < w * h; j++, k += 3) KM[j] = u8[k] === k0 && u8[k + 1] === k1 && u8[k + 2] === k2 ? 1 : 0; } return KM[qy * w + qx] === 1; };
      if (O.water || O.plain) keyAt(0, 0);
      const DE = [];   // drop spots near its rim, finished after the rock is drawn
      const sx0 = Math.max(0, fx >> 3), sx1 = Math.min(W8 - 1, (fx + w - 1) >> 3), sy0 = Math.max(0, fy >> 3), sy1 = Math.min(H8 - 1, (fy + h - 1) >> 3);
      for (let sy = sy0; sy <= sy1; sy++) for (let sx = sx0; sx <= sx1; sx++) {
        const i = sy * W8 + sx, g = GR[i]; if (!g) continue;
        if (g === 0xFFFE || g === 0xFFFD) {   // the flood (v292: 0xFFFD is water cut into the open plain, with a dark mud bank: the broken dam's pool)
          const bk = g === 0xFFFD ? 0.8 : 0.5;
          const px0 = sx * 8 - fx, py0 = sy * 8 - fy;
          // v267 shore: next to the game's own ground the 8 px steps become a wobbly, rounded waterline. A smooth field
          // (spot centres: water or mountain 1, ground 0, bilinear, plus a slow wobble) cuts each pixel; ground-side pixels
          // take the picture's own shore mirrored across the line, darkened where wet, and a pale foam line rims the water
          let edge = false; for (let dy = -1; dy <= 1 && !edge; dy++) for (let dx = -1; dx <= 1; dx++) { const nx = sx + dx, ny = sy + dy; if (nx >= 0 && ny >= 0 && nx < W8 && ny < H8 && GR[ny * W8 + nx] === 0) { edge = true; break; } }
          const wv = (ax, ay) => (ax < 0 || ay < 0 || ax >= W8 || ay >= H8 || GR[ay * W8 + ax] !== 0) ? 1 : 0;
          for (let y = 0; y < 8; y++) { const py = py0 + y; if (py < 0 || py >= h) continue; const Y = sy * 8 + y;
            for (let x = 0; x < 8; x++) { const px = px0 + x; if (px < 0 || px >= w) continue;
              const kk = off + (py * w + px) * 3; if (u8[kk] !== k0 || u8[kk + 1] !== k1 || u8[kk + 2] !== k2) continue;
              const X = sx * 8 + x, q = ((((Y + wy) & 31) << 5) + ((X + wx) & 31)) * 4;
              let fv = 1;
              if (edge) {
                const u = (X + 0.5) / 8 - 0.5, v = (Y + 0.5) / 8 - 0.5, ix = Math.floor(u), iy = Math.floor(v), tx = u - ix, ty = v - iy;
                fv = (wv(ix, iy) * (1 - tx) + wv(ix + 1, iy) * tx) * (1 - ty) + (wv(ix, iy + 1) * (1 - tx) + wv(ix + 1, iy + 1) * tx) * ty;
                if (bk > 0.5) {   // v292 banked water: a wider tent (18 px) over the spots so its 8 px steps round into a curving bank
                  let sw = 0, sv = 0; for (let j = -2; j <= 2; j++) for (let i2 = -2; i2 <= 2; i2++) { const ax = sx + i2, ay = sy + j, ddx = ax * 8 + 4 - X - 0.5, ddy = ay * 8 + 4 - Y - 0.5, wg = 1 - Math.sqrt(ddx * ddx + ddy * ddy) / 18; if (wg > 0) { sw += wg; sv += wg * wv(ax, ay); } }
                  fv = sv / sw; }
                fv += 0.13 * Math.sin(X * 0.41 + Y * 0.17) * Math.sin(Y * 0.33 - X * 0.11) + 0.05 * Math.sin(X * 1.3 + Y * 0.9);
                if (fv < bk) {   // shore: the nearest ground pixel's direction, mirrored a little further out
                  let best = 99, bx = 0, by = 0;
                  for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (let d = 1; d < Math.min(best, 12); d++) {
                    const qx = px + dx * d, qy = py + dy * d; if (qx < 0 || qy < 0 || qx >= w || qy >= h) break;
                    if (keyAt(qx, qy)) continue;
                    if (d < best) { best = d; bx = dx; by = dy; } break; }
                  if (best < 99) {
                    let qx = px + bx * (2 * best - 1), qy = py + by * (2 * best - 1);
                    if (qx < 0 || qy < 0 || qx >= w || qy >= h) { qx = px + bx * best; qy = py + by * best; }
                    let qk = off + (qy * w + qx) * 3; if (keyAt(qx, qy)) qk = off + ((py + by * best) * w + px + bx * best) * 3;
                    const wet = bk > 0.5 ? (fv > 0.5 ? 0.6 - 0.22 * (fv - 0.5) / 0.3 : fv > 0.3 ? 1 - (fv - 0.3) * 2 : 1) : fv > 0.38 ? 0.72 + (0.5 - fv) * 2.3 : 1;
                    u8[kk] = u8[qk] * wet; u8[kk + 1] = u8[qk + 1] * wet; u8[kk + 2] = u8[qk + 2] * wet;
                    if (tags) tags[py * w + px] = 0; drawn++; continue;
                  }
                  fv = bk;
                }
              }
              let R = water[q], G = water[q + 1], B = water[q + 2];
              { const L = 0.3 * R + 0.59 * G + 0.11 * B, tl = O.wtone ? O.wtone[0] : 0.9, tc = O.wtone ? O.wtone[1] : 0.4; R = L * tl + (R - L) * tc; G = L * tl + (G - L) * tc; B = L * tl + (B - L) * tc; }   // v289 step 7: greyer flood water (the bright teal stood out), close to the ruins' own pools; O.wtone (v303, Edoras' rivers) sets it per layer
              if (fv < bk + 0.08) { const a = 0.4 * (bk + 0.08 - fv) / 0.08; R += (196 - R) * a; G += (206 - G) * a; B += (200 - B) * a; }   // foam at the waterline
              const hh = ((X * 73856093) ^ (Y * 19349663) ^ (wt * 83492791)) >>> 0;   // glints: a few bright pixels, new ones every 1/4 s
              if (hh % 997 === 0) { R = R + 90 > 255 ? 255 : R + 90; G = G + 100 > 255 ? 255 : G + 100; B = B + 100 > 255 ? 255 : B + 100; }
              u8[kk] = R; u8[kk + 1] = G; u8[kk + 2] = B;
              if (tags) tags[py * w + px] = 0; drawn++;
            } }
          continue;
        }
        if (g === 0xFFFF) {   // the drop
          const k = SH[i], px0 = sx * 8 - fx, py0 = sy * 8 - fy;
          for (let y = 0; y < 8; y++) { const py = py0 + y; if (py < 0 || py >= h) continue; const du = k * 8 + y, pr = ((py + pv) % PH) * PW;
            for (let x = 0; x < 8; x++) { const px = px0 + x; if (px < 0 || px >= w) continue;
              const kk = off + (py * w + px) * 3; if (u8[kk] !== k0 || u8[kk + 1] !== k1 || u8[kk + 2] !== k2) continue;
              let q = -1;
              if (k < 255 && du < FH) { const c = (((sx * 8 + x) % FW) + FW) % FW, fq = (du * FW + c) * 4; if (face[fq + 3]) { u8[kk] = face[fq]; u8[kk + 1] = face[fq + 1]; u8[kk + 2] = face[fq + 2]; q = 0; } }
              if (q < 0) { const pq = (pr + (px + pu) % PW) * 4; u8[kk] = plain[pq]; u8[kk + 1] = plain[pq + 1]; u8[kk + 2] = plain[pq + 2]; }
              if (tags) tags[py * w + px] = 0; drawn++;
            } }
          let near = false; for (let dy = -6; dy <= 6 && !near; dy++) for (let dx = -6; dx <= 6; dx++) { if (dx && dy) continue; const nx = sx + dx, ny = sy + dy; if (nx >= 0 && ny >= 0 && nx < W8 && ny < H8 && GR[ny * W8 + nx] !== 0xFFFF) { near = true; break; } }
          if (near) DE.push(sx, sy);
          continue;
        }
        const r = RK[i], f = 1 - O.shade * SH[i] / 15, row = RG[g] * 16, gb = g * 64, rb = r * 256;
        const px0 = sx * 8 - fx, py0 = sy * 8 - fy;
        for (let y = 0; y < 8; y++) { const py = py0 + y; if (py < 0 || py >= h) continue;
          for (let x = 0; x < 8; x++) { const px = px0 + x; if (px < 0 || px >= w) continue;
            const k = off + (py * w + px) * 3; if (u8[k] !== k0 || u8[k + 1] !== k1 || u8[k + 2] !== k2) continue;
            const q = rb + (y * 8 + x) * 4; let R, G, B;
            if (r && rock[q + 3]) { R = rock[q]; G = rock[q + 1]; B = rock[q + 2]; }
            else { const gi = ground[gb + y * 8 + x], p = (gi ? row + gi : 0) * 3; R = PC[p]; G = PC[p + 1]; B = PC[p + 2]; }
            u8[k] = R * f; u8[k + 1] = G * f; u8[k + 2] = B * f;
            if (tags) tags[py * w + px] = 0; drawn++;
          } }
      }
      // v269 the drop's sides: the 8 px steps where rock or ground meets the far valley become a ragged rim (the same
      // rock juts out 0-15 px along a rocky wobble; rim pixels copy the nearest rock or ground shifted by whole spots across
      // the line), and the valley darkens towards the side and lower walls, so the drop reads as a deep cut, not a
      // flat picture pasted beside the rock. The upper edge keeps its earth bank (face).
      const isDrop = (X, Y) => { const ax = X >> 3, ay = Y >> 3; return ax < 0 || ay < 0 || ax >= W8 || ay >= H8 || GR[ay * W8 + ax] === 0xFFFF; };
      for (let e = 0; e < DE.length; e += 2) {
        const sx = DE[e], sy = DE[e + 1], k = SH[sy * W8 + sx], px0 = sx * 8 - fx, py0 = sy * 8 - fy;
        const run = (dx, dy) => { for (let n = 1; n <= 6; n++) if (!isDrop((sx + dx * n) * 8, (sy + dy * n) * 8)) return n; return 99; };
        const kr = run(1, 0), kl = run(-1, 0), kd = run(0, 1), ku = run(0, -1);
        for (let y = 0; y < 8; y++) { const py = py0 + y; if (py < 0 || py >= h) continue; const Y = sy * 8 + y, du = k * 8 + y;
          for (let x = 0; x < 8; x++) { const px = px0 + x; if (px < 0 || px >= w) continue;
            if (!keyAt(px, py)) continue;
            const X = sx * 8 + x;
            if (k < 255 && du < FH) { const c = ((X % FW) + FW) % FW; if (face[(du * FW + c) * 4 + 3]) continue; }   // the earth bank stays
            const kk = off + (py * w + px) * 3;
            // how far the rock juts out here (0-15 px): slow swells plus a rockier small wobble
            const R = 7 + 5 * Math.sin(Y * 0.11 + X * 0.05) * Math.sin(Y * 0.047 - X * 0.03 + 1.3) + 2.5 * Math.sin(Y * 0.37 + X * 0.21) + 1.2 * Math.sin(Y * 1.1 - X * 0.7);
            // nearest rock or ground straight right, left, down or up, from the spot's own counts (cheap on a phone)
            let best = 99, bx = 0, by = 0; const dR = (7 - x) + 8 * kr - 7, dL = x + 8 * kl - 7, dD = (7 - y) + 8 * kd - 7, dU = y + 8 * ku - 7;
            if (dR < best) { best = dR; bx = 1; by = 0; } if (dL < best) { best = dL; bx = -1; by = 0; }
            if (dD < best) { best = dD; bx = 0; by = 1; } if (dU < best) { best = dU; bx = 0; by = -1; }
            if (best >= 44 || by < 0) continue;   // the upper edge has its earth bank
            if (best <= R) {   // ragged rim: the rock (or ground) mirrored past the old straight line
              // shifted whole spots (not mirrored), so the rock's own grain carries on unflipped
              let m = Math.ceil(best / 8) * 8, qx = px + bx * m, qy = py + by * m;
              if (qx < 0 || qy < 0 || qx >= w || qy >= h || isDrop(X + bx * m, Y + by * m)) { m += 8; qx = px + bx * m; qy = py + by * m; }
              if (qx < 0 || qy < 0 || qx >= w || qy >= h || isDrop(X + bx * m, Y + by * m)) { qx = px + bx * best; qy = py + by * best; }
              const qk = off + (qy * w + qx) * 3, lip = best > R - 1.5 ? 0.55 : 1;
              u8[kk] = u8[qk] * lip; u8[kk + 1] = u8[qk + 1] * lip; u8[kk + 2] = u8[qk + 2] * lip;
              continue;
            }
            const dd = best - R; if (dd >= 28) continue;
            let f = 0.38 + 0.62 * Math.pow(dd / 28, 0.7);
            if (dd < 2) f *= 0.6;   // a dark lip right under the rim
            u8[kk] *= f; u8[kk + 1] *= f; u8[kk + 2] *= f;
          } }
      }
      dbg.drawn = drawn;
      // v285: firelight round the forge braziers (smoke vents): a warm pool on the ground that flickers like a fire
      if (O.vents) for (let v = 0; v < O.vents.length; v++) {
        const vk = O.vents[v][2]; if (vk !== 1 && vk !== 2) continue;   // v290: [x, y, 2] is a camp fire on the ground (the war camp's fire ring): the pool sits on the vent
        const gx = O.vents[v][0] - fx, gy = O.vents[v][1] - fy + (vk === 2 ? 0 : 24), R = vk === 2 ? 64 : 54;
        if (gx < -R || gx > w + R || gy < -R || gy > h + R) continue;
        const fl = 0.78 + 0.13 * Math.sin(now * 11.3 + v * 2.1) + 0.09 * Math.sin(now * 23.7 + v) * Math.sin(now * 5.1);
        const xa = Math.max(0, Math.floor(gx - R)), xb = Math.min(w - 1, Math.ceil(gx + R)), ya = Math.max(0, Math.floor(gy - R * 0.6)), yb = Math.min(h - 1, Math.ceil(gy + R * 0.6));
        for (let py = ya; py <= yb; py++) for (let px = xa; px <= xb; px++) {
          const dx = (px - gx) / R, dy = (py - gy) / (R * 0.6), dd = dx * dx + dy * dy; if (dd >= 1) continue;
          const a = 0.34 * fl * (1 - dd) * (1 - dd), kk = off + (py * w + px) * 3;
          u8[kk] = Math.min(255, u8[kk] + 150 * a + u8[kk] * a * 0.5); u8[kk + 1] = Math.min(255, u8[kk + 1] + 80 * a + u8[kk + 1] * a * 0.25); u8[kk + 2] = Math.min(255, u8[kk + 2] + 18 * a);
        }
      }
      // steam from the drowned pits: soft puffs rise ~80 px, drift with the wind, swell and fade; drawn over everything.
      // v282: a vent [x, y, 1] is smoke (the forge yard's braziers): grey sooty puffs that start thin and rise higher
      if (O.vents) for (let v = 0; v < O.vents.length; v++) {
        const vx = O.vents[v][0] - fx, vy = O.vents[v][1] - fy, cf = O.vents[v][2] === 2, sm = O.vents[v][2] === 1 || cf;
        if (vx < -60 || vx > w + 60 || vy < -20 || vy > h + 140) continue;
        if (cf) for (let n = 0; n < 7; n++) {   // v290 camp fire: embers rising from the logs, a thinner smoke above
          const ph = (now / 1.7 + n / 7 + v * 0.29) % 1, s = Math.sin(v * 3.17 + n * 91.7) * 43758.5453, rj = s - Math.floor(s);
          const ex = Math.round(vx + (rj - 0.5) * 34 + Math.sin(now * 2.3 + n) * 4 * ph), ey = Math.round(vy - 4 - ph * 46), ea = (1 - ph) * (0.55 + 0.45 * Math.sin(now * 17 + n * 5));
          if (ex < 0 || ex >= w - 1 || ey < 0 || ey >= h - 1 || ea <= 0) continue;
          for (const [qx, qy, f] of [[0, 0, 1], [1, 0, 0.5], [0, 1, 0.5]]) { const kk = off + ((ey + qy) * w + ex + qx) * 3, a = ea * f;
            u8[kk] = Math.min(255, u8[kk] + 230 * a); u8[kk + 1] = Math.min(255, u8[kk + 1] + 120 * a); u8[kk + 2] = Math.min(255, u8[kk + 2] + 20 * a); }
        }
        for (let n = 0; n < 12; n++) {
          const ph = (now / 6 + n / 12 + v * 0.37) % 1, s = Math.sin(v * 12.9898 + n * 78.233) * 43758.5453, rj = s - Math.floor(s);
          const cx = vx + (rj - 0.5) * (sm ? 4 : 10) + ph * 16 + Math.sin(now * 0.8 + n + v) * 3 * ph, cy = vy - ph * (sm ? 120 : 90), rad = cf ? 3 + ph * 13 : sm ? 4 + ph * 18 : 6 + ph * 18;
          const a0 = (cf ? 0.42 : sm ? 0.85 : 0.75) * Math.sin(Math.PI * Math.pow(ph, 0.75)) * (1 - ph * 0.5) * (0.7 + 0.3 * rj), cr = sm ? 26 : 222, cg = sm ? 24 : 224, cb = sm ? 24 : 220;
          const xa = Math.max(0, Math.floor(cx - rad)), xb = Math.min(w - 1, Math.ceil(cx + rad)), ya = Math.max(0, Math.floor(cy - rad)), yb = Math.min(h - 1, Math.ceil(cy + rad));
          for (let py = ya; py <= yb; py++) for (let px = xa; px <= xb; px++) {
            const dd = ((px - cx) * (px - cx) + (py - cy) * (py - cy)) / (rad * rad); if (dd >= 1) continue;
            const a = a0 * Math.sqrt(1 - dd), kk = off + (py * w + px) * 3;
            u8[kk] += (cr - u8[kk]) * a; u8[kk + 1] += (cg - u8[kk + 1]) * a; u8[kk + 2] += (cb - u8[kk + 2]) * a;
          }
        }
      }
    });

    // v266 Isengard's sound (plan step 8, "life"): wind over the plain, water lapping and bubbling in the drowned pits,
    // steam hissing from the vents and, now and then, a warg pack howling in the distance. Made in WebAudio on the game's
    // own sound player (window.__preAudio, so it starts from the same Play tap on phones); it follows the camera
    // (window.__mtnView, set each frame while Isengard is shown) and fades out within half a second of leaving it.
    if (O.ambience !== false) (() => {   // (Isengard's; v298 a layer can go without)
      let A = null, out = null, wind = null, water = null, steam = null, nextHowl = 0, nextBub = 0;
      const amb = { wind: 0, water: 0, steam: 0, howls: 0 }; window.__ambDbg = amb;
      const noise = (ctx, brown) => { const n = ctx.sampleRate * 4, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0); let l = 0;
        for (let i = 0; i < n; i++) { const r = Math.random() * 2 - 1; if (brown) { l = (l + 0.02 * r) / 1.02; d[i] = l * 3.5; } else d[i] = r; }
        const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; return s; };
      const chain = (ctx, src, nodes, g0) => { let n = src; for (const f of nodes) { n.connect(f); n = f; } const g = ctx.createGain(); g.gain.value = g0; n.connect(g); g.connect(out); src.start(); return g; };
      const filt = (ctx, type, f, q) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; if (q) b.Q.value = q; return b; };
      const setup = () => {
        const ctx = window.__preAudio; if (!ctx || ctx.state !== "running") return false;
        A = ctx; out = ctx.createGain(); out.gain.value = 0; out.connect(ctx.destination);
        const wl = filt(ctx, "lowpass", 520, 0.7); wind = { g: chain(ctx, noise(ctx, true), [wl], 0), f: wl, gust: 0.5 };
        const wb = filt(ctx, "bandpass", 700, 0.9); water = { g: chain(ctx, noise(ctx, false), [wb, filt(ctx, "lowpass", 1600)], 0), f: wb };
        steam = { g: chain(ctx, noise(ctx, false), [filt(ctx, "highpass", 2600), filt(ctx, "bandpass", 5200, 0.6)], 0) };
        return true;
      };
      // a bubble: a short sine whose pitch rises as it closes (real bubbles ring upward), quiet and soft at both ends
      const bubble = (t, vol) => { const o = A.createOscillator(), g = A.createGain(), f0 = 380 + Math.random() * 700;
        o.type = "sine"; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f0 * (1.6 + Math.random() * 0.6), t + 0.06);
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
        o.connect(g); g.connect(out); o.start(t); o.stop(t + 0.1); };
      // a far howl: a breathy saw through two vowel formants, rising, held with a slow wobble, then sinking away; a
      // second, quieter voice answers a moment later; a lowpass and a little echo put it far off
      const howl = (t, vol) => {
        const lp = filt(A, "lowpass", 1500), dl = A.createDelay(1), fb = A.createGain(); dl.delayTime.value = 0.23; fb.gain.value = 0.28;
        lp.connect(out); lp.connect(dl); dl.connect(fb); fb.connect(dl); dl.connect(out);
        const voice = (t0, f, v, len) => { const o = A.createOscillator(), vib = A.createOscillator(), vg = A.createGain(), g = A.createGain();
          o.type = "sawtooth"; vib.frequency.value = 4.6; vg.gain.value = f * 0.012; vib.connect(vg); vg.connect(o.frequency);
          o.frequency.setValueAtTime(f * 0.62, t0); o.frequency.exponentialRampToValueAtTime(f, t0 + 0.55); o.frequency.setValueAtTime(f, t0 + 0.55 + len);
          o.frequency.exponentialRampToValueAtTime(f * 0.7, t0 + 1.4 + len);
          g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + 0.35); g.gain.setValueAtTime(v, t0 + 0.55 + len); g.gain.exponentialRampToValueAtTime(0.0001, t0 + 1.5 + len);
          const f1 = filt(A, "bandpass", 760, 4), f2 = filt(A, "bandpass", 1150, 5), d = filt(A, "lowpass", 900), dg = A.createGain(), m = A.createGain(); dg.gain.value = 0.3;
          o.connect(f1); o.connect(f2); o.connect(d); d.connect(dg); f1.connect(m); f2.connect(m); dg.connect(m); m.connect(g); g.connect(lp);
          o.start(t0); vib.start(t0); o.stop(t0 + 1.6 + len); vib.stop(t0 + 1.6 + len); };
        voice(t, 520 + Math.random() * 60, vol, 0.9 + Math.random() * 0.5);
        if (Math.random() < 0.7) voice(t + 0.8 + Math.random() * 0.9, 600 + Math.random() * 80, vol * 0.6, 0.6 + Math.random() * 0.4);
        amb.howls++; };
      const near = (x, y) => {   // water and vent amounts round the listener, 0..1, nearer counts more
        let wa = 0, st = 0; if (GR) { for (let dy = -22; dy <= 22; dy += 2) for (let dx = -26; dx <= 26; dx += 2) { const sx = (x >> 3) + dx, sy = (y >> 3) + dy;
          if (sx < 0 || sy < 0 || sx >= W8 || sy >= H8 || (GR[sy * W8 + sx] !== 0xFFFE && GR[sy * W8 + sx] !== 0xFFFD)) continue; wa += 1 / (1 + (dx * dx + dy * dy) / 60); } }
        if (O.vents) for (const v of O.vents) { if (v[2] === 1 || v[2] === 2) continue; const d2 = (v[0] - x) ** 2 + (v[1] - y) ** 2; if (d2 < 260 * 260) st += 1 / (1 + d2 / (70 * 70)); }
        return [Math.min(1, wa / 28), Math.min(1, st / 1.6)]; };
      setInterval(() => { try {
        if (!A && !setup()) return;
        const v = window.__mtnView, on = !!(v && v.level === O.level && performance.now() - v.t < 400) && A.state === "running", t = A.currentTime;
        out.gain.setTargetAtTime(on ? 1 : 0, t, on ? 0.6 : 0.12);
        if (!on) return;
        const [wa, st] = near(v.x, v.y);
        // gusts: a slow random walk; the plain is windier than the pits' hollows
        wind.gust = Math.max(0.15, Math.min(1, wind.gust + (Math.random() - 0.5) * 0.18));
        const wv = 0.08 * (0.35 + 0.65 * wind.gust) * (1 - 0.5 * wa);
        wind.g.gain.setTargetAtTime(wv, t, 0.5); wind.f.frequency.setTargetAtTime(320 + 520 * wind.gust, t, 0.6);
        water.g.gain.setTargetAtTime(0.09 * wa * (0.6 + 0.4 * Math.random()), t, 0.15); water.f.frequency.setTargetAtTime(520 + Math.random() * 420, t, 0.2);
        steam.g.gain.setTargetAtTime(0.07 * st * (0.75 + 0.25 * Math.random()), t, 0.12);
        if (wa > 0.08 && t > nextBub) { bubble(t + Math.random() * 0.1, 0.04 + 0.06 * wa); nextBub = t + 0.12 + Math.random() * (1.4 - wa); }
        if (O.wolves && t > nextHowl) {   // a pack 300-1100 px away: out of sight but near enough to hear
          let best = 1e9; for (const w of O.wolves) { const d = Math.hypot(w[0] - v.x, w[1] - v.y); if (d > 300 && d < best) best = d; }
          if (best < 1100 && Math.random() < 0.5) howl(t + 0.05, 0.12 * (1 - best / 1300));
          nextHowl = t + 25 + Math.random() * 25;
        }
        amb.wind = +wv.toFixed(3); amb.water = +wa.toFixed(2); amb.steam = +st.toFixed(2);
      } catch (e) { amb.err = String(e); } }, 250);
    })();
  })();

  // v299 Helm's Deep's sound (2026-12-04): the storm over the Westfold. Rain hisses and patters (harder when the light
  // look rains harder, window.__rotkLook.Rain: at night), the wind gusts down from the White Mountains, thunder rolls far
  // off now and then, the Deeping Stream and the Isen rush when you are near them and, rarely, the great Horn of Helm
  // sounds from the Hornburg and echoes in the Deep. Same WebAudio pattern as Fangorn's (window.__helmsSound for tests).
  (() => {
    const RIVERS = [[[4871, 1626], [4816, 1936], [4706, 2286], [4426, 2786], [4156, 3186], [3556, 3736], [2656, 4136], [1756, 4336], [956, 4456]],
      [[906, 1436], [946, 2436], [876, 3336], [966, 4236], [856, 5136]]];   // the Deeping Stream and the Isen, region px
    const HORN = [3380, 600];   // the Hornburg's tower
    let A = null, out = null, rain = null, patter = null, wind = null, water = null, nextThunder = 0, nextHorn = 0, gust = 0.4;
    const dbg = { rain: 0, wind: 0, water: 0, thunders: 0, horns: 0 }; window.__helmsSound = dbg;
    const noise = (ctx) => { const n = ctx.sampleRate * 4, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1; const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; return s; };
    // patter: sparse clicks (single samples now and then) through a bright band, the drops on grass and stone
    const drops = (ctx) => { const n = ctx.sampleRate * 3, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() < 0.004 ? (Math.random() * 2 - 1) : 0; const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; return s; };
    const filt = (type, f, q) => { const b = A.createBiquadFilter(); b.type = type; b.frequency.value = f; if (q) b.Q.value = q; return b; };
    const chain = (src, nodes) => { let n = src; for (const f of nodes) { n.connect(f); n = f; } const g = A.createGain(); g.gain.value = 0; n.connect(g); g.connect(out); src.start(); return g; };
    const setup = () => {
      const ctx = window.__preAudio; if (!ctx || ctx.state !== "running") return false;
      A = ctx; out = ctx.createGain(); out.gain.value = 0; out.connect(ctx.destination);
      rain = { g: chain(noise(ctx), [filt("highpass", 1800), filt("lowpass", 7500)]) };
      patter = { g: chain(drops(ctx), [filt("bandpass", 3200, 0.8)]) };
      const wf = filt("lowpass", 400); wind = { g: chain(noise(ctx), [filt("highpass", 90), wf]), f: wf };
      water = { g: chain(noise(ctx), [filt("lowpass", 1100), filt("highpass", 140)]) };
      return true;
    };
    // thunder far off: a low noise burst that swells and rolls away over a few seconds
    const thunder = (t, vol) => { const s = noise(A), lp = filt("lowpass", 160 + Math.random() * 80), g = A.createGain(), len = 3 + Math.random() * 3;
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.4 + Math.random() * 0.5);
      g.gain.setTargetAtTime(vol * 0.5, t + 1.0, 0.5); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      s.connect(lp); lp.connect(g); g.connect(out); s.start(t); s.stop(t + len + 0.1); dbg.thunders++; };
    // the Horn of Helm: one long deep brass call that swells, holds and dies, echoing back from the walls of the Deep
    const horn = (t, vol) => { const lp = filt("lowpass", 900, 0.9), dl = A.createDelay(2), fb = A.createGain(), g = A.createGain(); dl.delayTime.value = 0.85; fb.gain.value = 0.42;
      lp.connect(g); g.connect(out); g.connect(dl); dl.connect(fb); fb.connect(dl); const eg = A.createGain(); eg.gain.value = 0.6; dl.connect(eg); eg.connect(out);
      const f = 98, len = 3.4, vib = A.createOscillator(), vg = A.createGain(); vib.frequency.value = 5; vg.gain.value = 0.8; vib.connect(vg);
      for (const [m, a] of [[1, 1], [2.005, 0.45], [3.01, 0.2]]) { const o = A.createOscillator(), og = A.createGain(); o.type = "sawtooth"; o.frequency.setValueAtTime(f * m * 0.94, t);
        o.frequency.exponentialRampToValueAtTime(f * m, t + 0.35); vg.connect(o.frequency); og.gain.value = a; o.connect(og); og.connect(lp); o.start(t); o.stop(t + len + 0.1); }
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.6); g.gain.setValueAtTime(vol, t + len - 1.0); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      vib.start(t); vib.stop(t + len + 0.1); dbg.horns++; };
    const segD = (x, y, pts) => { let d = 1e9; for (let i = 1; i < pts.length; i++) { const [ax, ay] = pts[i - 1], [bx, by] = pts[i], vx = bx - ax, vy = by - ay, L2 = vx * vx + vy * vy || 1;
      const u = Math.max(0, Math.min(1, ((x - ax) * vx + (y - ay) * vy) / L2)); d = Math.min(d, Math.hypot(x - ax - u * vx, y - ay - u * vy)); } return d; };
    setInterval(() => { try {
      if (!A && !setup()) return;
      const M = window.__wideM; if (!M || !M._rotk_iwram) return;
      const mp = window.__mp, onl = !!(mp && mp.online && mp.iwram), H = M.HEAPU8, iw = onl ? mp.iwram() : M._rotk_iwram();
      const here = H[iw + 0x41B0] === 1 && H[iw + 0x41F8] === 46 && H[iw + 0x4174] === 46 && A.state === "running", t = A.currentTime;
      out.gain.setTargetAtTime(here ? 1 : 0, t, here ? 0.8 : 0.12);
      if (!here) return;
      const r8 = (a) => H[iw + a], o = (r8(0x3c00) | r8(0x3c01) << 8 | r8(0x3c02) << 16 | r8(0x3c03) << 24) >>> 0;
      let x = 0, y = 0; if (o >= 0x02000000 && o < 0x02040000) { const ew = onl && mp.ewram ? mp.ewram() : M._rotk_ewram(), e = ew + o - 0x02000000; x = H[e + 0xae] | H[e + 0xaf] << 8; y = H[e + 0xb2] | H[e + 0xb3] << 8; }
      const rk = Math.max(0.3, Math.min(1, (window.__rotkLook && window.__rotkLook.Rain) || 0.55));
      let wa = 0; for (const p of RIVERS) wa = Math.max(wa, 1 - Math.min(1, segD(x, y, p) / 500));
      gust = Math.max(0.1, Math.min(1, gust + (Math.random() - 0.5) * 0.15));
      const rv = 0.05 * rk * (0.85 + 0.15 * Math.random()), wv = 0.06 * (0.3 + 0.7 * gust);
      rain.g.gain.setTargetAtTime(rv, t, 0.6); patter.g.gain.setTargetAtTime(0.09 * rk, t, 0.6);
      wind.g.gain.setTargetAtTime(wv, t, 0.7); wind.f.frequency.setTargetAtTime(260 + 420 * gust, t, 0.8);
      water.g.gain.setTargetAtTime(0.1 * wa * wa, t, 0.3);
      if (t > nextThunder) { if (nextThunder) thunder(t + Math.random() * 0.3, 0.08 + 0.07 * rk * Math.random()); nextThunder = t + 25 + Math.random() * 40; }
      if (t > nextHorn) { if (nextHorn && Math.random() < 0.5) horn(t + 0.2, 0.05 * Math.max(0.35, 1 - Math.hypot(x - HORN[0], y - HORN[1]) / 6000)); nextHorn = t + 150 + Math.random() * 120; }
      dbg.rain = +rv.toFixed(3); dbg.wind = +wv.toFixed(3); dbg.water = +wa.toFixed(2);
    } catch (e) { dbg.err = String(e); } }, 250);
  })();

  // v297 Fangorn's sound (plan step 8, "life", 2026-12-04): Tolkien's wood is quiet, close and old. The leaves
  // whisper overhead in slow waves, a bough creaks now and then, the Entwash's falls rush when you are near them and,
  // very rarely, far off in the trees, a deep slow "hoom-hom" (an Ent). WebAudio on the game's own player
  // (window.__preAudio), following the hero while the Fangorn region (level 37) is played; fades out on leaving.
  (() => {
    const FALLS = [[5264, 1640], [5464, 2104], [5900, 2282]];   // the Entwash level's three falls, region px
    let A = null, out = null, leaves = null, falls = null, nextCreak = 0, nextHoom = 0;
    const dbg = { leaves: 0, falls: 0, creaks: 0, hooms: 0 }; window.__fangornSound = dbg;
    const noise = (ctx) => { const n = ctx.sampleRate * 4, b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1; const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; return s; };
    const filt = (type, f, q) => { const b = A.createBiquadFilter(); b.type = type; b.frequency.value = f; if (q) b.Q.value = q; return b; };
    const chain = (src, nodes) => { let n = src; for (const f of nodes) { n.connect(f); n = f; } const g = A.createGain(); g.gain.value = 0; n.connect(g); g.connect(out); src.start(); return g; };
    const setup = () => {
      const ctx = window.__preAudio; if (!ctx || ctx.state !== "running") return false;
      A = ctx; out = ctx.createGain(); out.gain.value = 0; out.connect(ctx.destination);
      const lf = filt("bandpass", 2200, 0.6); leaves = { g: chain(noise(ctx), [filt("highpass", 900), lf]), f: lf, wave: 0.5 };
      falls = { g: chain(noise(ctx), [filt("lowpass", 1400), filt("highpass", 160)]) };
      return true;
    };
    // a bough creaking: a slow rough buzz whose pitch sags, through a narrow wooden resonance
    const creak = (t, vol) => { const o = A.createOscillator(), g = A.createGain(), bp = filt("bandpass", 380 + Math.random() * 260, 7), f0 = 55 + Math.random() * 40, len = 0.5 + Math.random() * 0.8;
      o.type = "sawtooth"; o.frequency.setValueAtTime(f0 * 1.25, t); o.frequency.exponentialRampToValueAtTime(f0, t + len);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.12); g.gain.setValueAtTime(vol, t + len * 0.7); g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      o.connect(bp); bp.connect(g); g.connect(out); o.start(t); o.stop(t + len + 0.05); dbg.creaks++; };
    // far off, an Ent: two deep humming notes, "hoom" then a lower "hom", soft, with a long echo through the trees
    const hoom = (t, vol) => { const lp = filt("lowpass", 420), dl = A.createDelay(1.5), fb = A.createGain(); dl.delayTime.value = 0.6; fb.gain.value = 0.35;
      lp.connect(out); lp.connect(dl); dl.connect(fb); fb.connect(dl); dl.connect(out);
      const note = (t0, f, len) => { const o = A.createOscillator(), o2 = A.createOscillator(), g = A.createGain(); o.type = "triangle"; o2.type = "sine"; o.frequency.value = f; o2.frequency.value = f * 2.01;
        const g2 = A.createGain(); g2.gain.value = 0.35; o2.connect(g2); g2.connect(g); o.connect(g); g.connect(lp);
        g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(vol, t0 + 0.35); g.gain.setValueAtTime(vol, t0 + len - 0.4); g.gain.exponentialRampToValueAtTime(0.0001, t0 + len);
        o.start(t0); o2.start(t0); o.stop(t0 + len + 0.05); o2.stop(t0 + len + 0.05); };
      const f = 72 + Math.random() * 10; note(t, f, 1.3); note(t + 1.45, f * 0.84, 1.8); dbg.hooms++; };
    setInterval(() => { try {
      if (!A && !setup()) return;
      const M = window.__wideM; if (!M || !M._rotk_iwram) return;
      const mp = window.__mp, onl = !!(mp && mp.online && mp.iwram), H = M.HEAPU8, iw = onl ? mp.iwram() : M._rotk_iwram();
      const here = H[iw + 0x41B0] === 1 && H[iw + 0x41F8] === 37 && H[iw + 0x4174] === 37 && A.state === "running", t = A.currentTime;
      out.gain.setTargetAtTime(here ? 1 : 0, t, here ? 0.8 : 0.12);
      if (!here) return;
      const r8 = (a) => H[iw + a], o = (r8(0x3c00) | r8(0x3c01) << 8 | r8(0x3c02) << 16 | r8(0x3c03) << 24) >>> 0;
      let x = 0, y = 0; if (o >= 0x02000000 && o < 0x02040000) { const ew = onl && mp.ewram ? mp.ewram() : M._rotk_ewram(), e = ew + o - 0x02000000; x = H[e + 0xae] | H[e + 0xaf] << 8; y = H[e + 0xb2] | H[e + 0xb3] << 8; }
      let fa = 0; for (const [fx, fy] of FALLS) fa = Math.max(fa, 1 - Math.min(1, Math.hypot(fx - x, fy - y) / 700));
      leaves.wave = Math.max(0.1, Math.min(1, leaves.wave + (Math.random() - 0.5) * 0.12));
      const lv = 0.035 * (0.3 + 0.7 * leaves.wave) * (1 - 0.6 * fa);
      leaves.g.gain.setTargetAtTime(lv, t, 0.9); leaves.f.frequency.setTargetAtTime(1500 + 1500 * leaves.wave, t, 1.0);
      falls.g.gain.setTargetAtTime(0.11 * fa * fa, t, 0.3);
      if (t > nextCreak) { if (nextCreak) creak(t + Math.random() * 0.2, 0.025 + Math.random() * 0.03); nextCreak = t + 7 + Math.random() * 14; }
      if (t > nextHoom) { if (nextHoom && Math.random() < 0.6) hoom(t + 0.1, 0.05 + Math.random() * 0.03); nextHoom = t + 70 + Math.random() * 70; }
      dbg.leaves = +lv.toFixed(3); dbg.falls = +fa.toFixed(2);
    } catch (e) { dbg.err = String(e); } }, 250);
  })();
