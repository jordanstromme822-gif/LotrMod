#if defined(__EMSCRIPTEN__) && !defined(ROTK_NODE_BENCH)
#define GBR_WEB_SINGLE 1
#endif
#include "runtime.h"
#include "runtime_arm.h"
#include "runtime_bus_bridge.h"
#include "gba_bus.h"
#include "gba_ppu.h"
#include "view_config.h"

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

// Zoomed-out view for Return of the King (2026-11-07).
//
// The game keeps only a 31x21-tile window of each world layer in VRAM, rebuilt
// from the level's block map whenever the camera crosses a tile. For a wider
// picture, the margins are drawn straight from that same block map:
//   block map:  u16 block index per 32x32 px cell, W cells per row
//               layer A at *0x03005FB4, layer B at *0x0300586C, W = u16 0x03005878
//   block set:  16 tile entries (4x4) per block, A at *0x03005FBC, B at *0x03005FC0
// Each frame the VRAM window of BG2 (foreground) and BG3 (ground) is matched
// against the block map to find which layer it shows and where its top-left
// tile sits in the level; only a verified match draws margins. BG1 (sky) is a
// repeating pattern and simply keeps wrapping; BG0 (HUD) stays native.
// Anything else (menus, maps, cutscenes) shows black side bars.
#if defined(ROTK_OLD_RUNTIME)   // speed comparison against a runtime without the repeat-frame skip
namespace gba { extern "C" { int g_ppu_repeat_skip = 0; unsigned g_ppu_view_sig = 0; } }
#else
namespace gba { extern "C" int g_ppu_repeat_skip; extern "C" unsigned g_ppu_view_sig; }
#endif
void champ_frame_solo();
namespace rotk_view {

struct Layer {
    bool ok = false;
    std::uint32_t map = 0, set = 0;  // CPU addresses (EWRAM, or ROM for big maps read straight from the cartridge)
    int ox = 0, oy = 0;              // level tile at VRAM map (0,0)
};

Layer layers[4];
int W = 0, H = 0;
bool ready = false;
bool enabled = false;
const std::uint8_t* ewram = nullptr;
const std::uint8_t* iwram = nullptr;
gba::GbaBus* bus = nullptr;
int last_status = -1;
// v246 (Jordan, 2026-11-22: "Replace the fallback to the wide screen"): inside a level the view never drops back to the
// zoomed-in native picture. When the VRAM match fails, the margins are placed from the camera, using where each layer
// sat relative to the camera at the last good match (learn[]); the current level's maps come from prepare (cur_*).
struct Learn { bool have = false; int l = 0, dx = 0, dy = 0; };
Learn learn[4];
bool cur_valid = false;
bool held = false;   // this frame's margins were placed from the camera (the page eases a slight zoom in, for depth)
// Jordan 2026-11-22: only the area being developed for now (the joined Isengard map in level slot 51).
inline bool camera_fallback_level() { return iwram && iwram[0x4174] == 51; }
std::uint32_t cur_maps[2] = {0, 0}, cur_sets[2] = {0, 0};
std::uint16_t cur_dispcnt = 0, cur_cnt[4] = {0, 0, 0, 0};
std::uint64_t memo_gen = 0;  // bumped whenever the block map may have changed

inline std::uint32_t rd32(const std::uint8_t* m, std::uint32_t o) {
    return m[o] | (m[o + 1] << 8) | (m[o + 2] << 16) | (std::uint32_t(m[o + 3]) << 24);
}
inline std::uint16_t rd16(const std::uint8_t* m, std::uint32_t o) {
    return static_cast<std::uint16_t>(m[o] | (m[o + 1] << 8));
}
inline bool ewram_ptr_ok(std::uint32_t p, std::uint32_t len) {
    return p >= 0x02000000u && p + len <= 0x02040000u;
}
// Big maps (v243, tools/bigmap): the block map and block set can live in ROM (0x08000000-0x09FFFFFF) instead of EWRAM.
inline const std::uint8_t* level_mem(std::uint32_t p, std::uint32_t len) {
    if (ewram_ptr_ok(p, len)) return ewram + (p - 0x02000000u);
    if (bus && p >= 0x08000000u && p < 0x0A000000u) {
        const std::uint32_t o = p - 0x08000000u;
        if (o + len <= bus->rom_size()) return bus->rom_ptr() + o;
    }
    return nullptr;
}

// Tile entry of level layer (map,set) at level tile (tx,ty); false if outside.
inline bool level_entry(std::uint32_t map, std::uint32_t set, int tx, int ty, std::uint16_t* out) {
    if (tx < 0 || ty < 0) return false;
    const int bx = tx >> 2, by = ty >> 2;
    if (bx >= W || by >= H) return false;
    const std::uint8_t* mp = level_mem(map + static_cast<std::uint32_t>(by * W + bx) * 2u, 2);
    if (!mp) return false;
    const std::uint16_t block = rd16(mp, 0);
    const std::uint8_t* sp = level_mem(set + static_cast<std::uint32_t>(block) * 32u +
                                       static_cast<std::uint32_t>((ty & 3) * 8 + (tx & 3) * 2), 2);
    if (!sp) return false;
    *out = rd16(sp, 0);
    return true;
}

void prepare(const std::uint8_t* io) {
    ++memo_gen;
    ready = false;
    cur_valid = false;
    for (auto& l : layers) l.ok = false;
    bus = gbarecomp::active_bus();
    if (!bus || !io) return;
    ewram = bus->ewram_ptr();
    iwram = bus->iwram_ptr();
    const std::uint8_t* vram = bus->vram_read_view().data();
    if (rd32(iwram, 0x41B0) != 1) return;  // not in a level
    W = rd16(iwram, 0x5878);
    if (W <= 0 || W > 256) return;
    const std::uint32_t mapA = rd32(iwram, 0x5FB4), mapB = rd32(iwram, 0x586C);
    const std::uint32_t setA = rd32(iwram, 0x5FBC), setB = rd32(iwram, 0x5FC0);
    if (!level_mem(mapA, 2) || !level_mem(mapB, 2) || !level_mem(setA, 32) || !level_mem(setB, 32)) return;
    H = rd16(iwram, 0x5864);                               // the level's height in cells (v243: maps can be taller than
    if (H <= 0 || H > 1024) H = 0x2800 / (2 * W);          // the old 0x2800-byte buffer); old rule as a fallback
    const int camx = static_cast<int>(rd32(iwram, 0x5880)), camy = static_cast<int>(rd32(iwram, 0x5884));
    const std::uint32_t maps[2] = {mapA, mapB};
    const std::uint32_t sets[2] = {setA, setB};
    const std::uint16_t dispcnt = rd16(io, 0);
    cur_valid = true; cur_dispcnt = dispcnt;
    for (int i = 0; i < 2; ++i) { cur_maps[i] = maps[i]; cur_sets[i] = sets[i]; }
    for (int bg = 2; bg < 4; ++bg) cur_cnt[bg] = rd16(io, 0x08 + bg * 2);
    for (int bg = 2; bg < 4; ++bg) {
        if (!(dispcnt & (0x100 << bg))) continue;
        const std::uint16_t cnt = rd16(io, 0x08 + bg * 2);
        if (cnt >> 14) continue;  // expect a 256x256 map
        const std::uint32_t sb = ((cnt >> 8) & 31u) * 0x800u;
        int best = -1, best_l = 0, best_x = 0, best_y = 0;
        for (int l = 0; l < 2; ++l) {
            for (int dy = -3; dy <= 3; ++dy) {
                for (int dx = -3; dx <= 3; ++dx) {
                    const int ox = (camx >> 3) + dx, oy = (camy >> 3) + dy;
                    int match = 0, total = 0;
                    for (int row = 0; row < 21; row += 2) {
                        for (int col = 0; col < 31; col += 2) {
                            std::uint16_t e;
                            const std::uint16_t hw = rd16(vram, sb + static_cast<std::uint32_t>(row * 32 + col) * 2u);
                            ++total;
                            if (level_entry(maps[l], sets[l], ox + col, oy + row, &e) && e == hw) ++match;
                        }
                    }
                    if (match * 100 >= total * 95 && match > best) {
                        best = match; best_l = l; best_x = ox; best_y = oy;
                    }
                }
            }
        }
        if (best >= 0) {
            layers[bg].ok = true;
            layers[bg].map = maps[best_l];
            layers[bg].set = sets[best_l];
            layers[bg].ox = best_x;
            layers[bg].oy = best_y;
        }
    }
    ready = layers[3].ok;
    if (ready) {
        for (int bg = 2; bg < 4; ++bg) {
            if (!layers[bg].ok) continue;
            learn[bg] = {true, layers[bg].map == mapA ? 0 : 1, layers[bg].ox - (camx >> 3), layers[bg].oy - (camy >> 3)};
        }
    }
}

// Inside a level with no VRAM match: place each shown layer from the camera (v246).
bool place_from_camera(int cx, int cy) {
    if (!cur_valid || !learn[3].have) return false;
    bool any = false;
    for (int bg = 2; bg < 4; ++bg) {
        layers[bg].ok = false;
        if (!learn[bg].have || !(cur_dispcnt & (0x100 << bg)) || (cur_cnt[bg] >> 14)) continue;
        layers[bg].ok = true;
        layers[bg].map = cur_maps[learn[bg].l];
        layers[bg].set = cur_sets[learn[bg].l];
        layers[bg].ox = cx + learn[bg].dx;
        layers[bg].oy = cy + learn[bg].dy;
        any |= bg == 3;
    }
    return any;
}

int tile_provider(int bg, int x, int y, std::uint16_t* entry) {
    if (!ready) return gba::kWsTilemapUnavailable;
    if (bg == 1) return gba::kWsTilemapKeepWrapped;  // sky repeats
    if (bg < 2 || !layers[bg].ok) return gba::kWsTilemapUnavailable;
    int hofs, vofs;
    if (gba::g_ws_margin_scroll_override_on) {
        hofs = gba::g_ws_margin_scroll_override[bg][0];
        vofs = gba::g_ws_margin_scroll_override[bg][1];
    } else {
        const std::uint8_t* io = gba::g_ws_render_io ? gba::g_ws_render_io : bus->io().raw();
        hofs = rd16(io, 0x10 + bg * 4) & 511;
        vofs = rd16(io, 0x12 + bg * 4) & 511;
    }
    const int px = x + hofs, py = y + vofs;
    const int tx = layers[bg].ox + (px >= 0 ? px >> 3 : -((7 - px) >> 3));
    const int ty = layers[bg].oy + (py >= 0 ? py >> 3 : -((7 - py) >> 3));
    // Neighbouring pixels share a tile: remember the last answer per layer.
    struct Memo { std::uint64_t gen = ~0ull; int tx = 0, ty = 0; std::uint32_t map = 0, set = 0; bool ok = false; std::uint16_t e = 0; };
    static Memo memo[4];
    Memo& m = memo[bg];
    if (m.gen == memo_gen && m.tx == tx && m.ty == ty && m.map == layers[bg].map && m.set == layers[bg].set) {
        if (m.ok) *entry = m.e;
        return m.ok ? gba::kWsTilemapReplace : gba::kWsTilemapUnavailable;
    }
    std::uint16_t e = 0;
    const bool ok = level_entry(layers[bg].map, layers[bg].set, tx, ty, &e);
    m = {memo_gen, tx, ty, layers[bg].map, layers[bg].set, ok, e};
    if (ok) *entry = e;
    return ok ? gba::kWsTilemapReplace : gba::kWsTilemapUnavailable;
}

// The PC build lets the game place sprite pieces up to x=383 (ROM patch at
// 0x08002F90); raw 240..383 is the right margin, everything else keeps the
// hardware's signed meaning.
int obj_x_provider(int raw_x, int* out_x) {
    if (ready && raw_x >= 240 && raw_x < 384) { *out_x = raw_x; return 1; }
    return 0;
}

// 4:3 view (Jordan, 2026-11-07): 320x240, 40 px above and below the native
// picture. The PC ROM also lets sprite pieces reach y=200 (0x08002F88), so raw
// y 160..200 is the bottom margin and 201..255 the top one.
constexpr int kExtraY = 40;
int obj_y_provider(int, std::uint16_t attr0, std::uint16_t, std::uint16_t, int* out_y) {
    if (!ready) return 0;
    const int raw = attr0 & 0xFF;
    *out_y = raw <= 200 ? raw : raw - 256;
    return 1;
}

// The HUD (BG0 rows 120..159) moves down to the bottom of the taller picture.
int hud_provider(int bg, int x, int y, int* sx, int* sy) {
    if (bg != 0 || !ready) return 0;
    if (y >= 160) {
        if (x < 0 || x >= 240 || y - kExtraY < 120) return -1;
        *sx = x; *sy = y - kExtraY;
        return 1;
    }
    if (y >= 120) return -1;
    return 0;
}

void geometry(gbarecomp::ViewGeometry* g, int, int) {
    if (!g || g->width <= 240) return;
    g->height = 160 + 2 * kExtraY;
    g->extra_top = g->extra_bottom = kExtraY;
}

void install(std::uint32_t, std::uint32_t) {
    enabled = true;
    gba::g_ws_tilemap_provider = tile_provider;
    gba::g_ws_authored_margin_layers = 1;
    gba::g_ws_obj_native_clip = 0;
    gba::g_ws_obj_x_provider = obj_x_provider;
    gba::g_ws_obj_attr_y_provider = obj_y_provider;
    gba::g_ws_bg_xy_provider = hud_provider;
    gba::g_ws_bg_xy_provider_layers = 1;
    gba::g_ws_pillarbox = 1;
    // Engine speed (2026-11-21): tile_provider answers per 8x8 tile, so the renderer may reuse a tile's answer for its
    // next pixels. ROTK_TILE_CACHE=0 turns it off.
    { const char* e = std::getenv("ROTK_TILE_CACHE"); gba::g_ws_tilemap_tile_invariant = (e && e[0] == '0') ? 0 : 1; }
    // Same speed-up: the providers above only read game memory, so the renderer may draw the wide rows front to back
    // (hidden pixels skipped) and whole tiles at a time. ROTK_ORDERED=0 turns it off.
    { const char* e = std::getenv("ROTK_ORDERED"); if (e && e[0] == '0') gba::clear_read_only_wide_bg_providers(); else gba::publish_read_only_wide_bg_providers(nullptr, true); }
}

void frame(const gbarecomp::ExtendedViewFrameInfo* f) {
    ::champ_frame_solo();   // v350 champions, 1-player games (link games run it after each frame)
    if (!enabled || !f) return;
    prepare(f->io);
    held = false;
    // Steady view (phone report 2026-11-07: shop screen kept changing size and the edges flickered). The block-map
    // match can drop out over menus drawn on top of a level or near map edges. Outside levels the wide view needs 10
    // good frames in a row; in the joined Isengard level it shows at once and never falls back (v246, place_from_camera).
    static int good = 0;
    static bool shown = false;
    const bool in_level = iwram && rd32(iwram, 0x41B0) == 1;
    const int cx = iwram ? static_cast<int>(rd32(iwram, 0x5880)) >> 3 : 0;
    const int cy = iwram ? static_cast<int>(rd32(iwram, 0x5884)) >> 3 : 0;
    if (ready) {
        ++good;
        if (!shown && (good >= 10 || (in_level && camera_fallback_level()))) shown = true;
        if (!shown) ready = false;
    } else {
        good = 0;
        // v246: in the joined Isengard level never the zoomed-in picture. Layers are placed from the camera with the offsets of the
        // last good match and the level's current maps (big maps swap tile sets as the hero walks).
        if (in_level && camera_fallback_level() && place_from_camera(cx, cy)) {
            ++memo_gen;
            ready = true; shown = true; held = true;
        } else {
            shown = false;
        }
    }
    gba::g_ws_pillarbox = ready ? 0 : 1;
    {   // What the wide margins are drawn from, for the repeat-frame skip (gba_ppu.cpp g_ppu_view_sig).
        std::uint32_t h = 2166136261u;
        const auto mix = [&h](std::uint32_t v) { h = (h ^ v) * 16777619u; };
        mix(ready); mix(static_cast<std::uint32_t>(W));
        for (const auto& l : layers) { mix(l.ok); mix(l.map); mix(l.set); mix(static_cast<std::uint32_t>(l.ox)); mix(static_cast<std::uint32_t>(l.oy)); }
        if (ready && ewram) {
            std::uint32_t done[4]; int nd = 0;
            for (const auto& l : layers) {
                if (!l.ok || !ewram_ptr_ok(l.map, 0x2800u)) continue;   // a map in ROM never changes: its address is enough
                bool seen = false; for (int i = 0; i < nd; ++i) seen |= done[i] == l.map;
                if (seen) continue; done[nd++] = l.map;
                const std::uint32_t off = l.map - 0x02000000u;
                const std::uint32_t* m = reinterpret_cast<const std::uint32_t*>(ewram + off);
                if (reinterpret_cast<std::uintptr_t>(m) & 3u) { for (std::uint32_t o = 0; o < 0x2800u; ++o) mix(ewram[off + o]); }
                else for (std::uint32_t o = 0; o < 0x2800u / 4u; ++o) mix(m[o]);
            }
        }
        gba::g_ppu_view_sig = h;
    }
    const int status = ready ? 1 : 0;
    if (status != last_status && std::getenv("ROTK_VIEW_LOG")) {
        std::fprintf(stderr, "[rotk:view] %s frame=%llu bg2=%d bg3=%d\n", ready ? "wide" : "native",
                     static_cast<unsigned long long>(f->frame_count), layers[2].ok, layers[3].ok);
    }
    last_status = status;
}

}  // namespace rotk_view
extern "C" int rotk_view_held() { return rotk_view::held ? 1 : 0; }


// ---- P2 partner: two linked games in one process (Jordan, 2026-11-08) ----
// The shown game (machine 0, Jordan) keeps the wide view, 60 fps smoothing and
// sound; machine 1 (P2) runs alongside with no picture. Its buttons come from the
// page (g_link_p2_keys), which runs the P2 bot.
#include "multiplayer_session.h"
#include "frame_smooth.h"
#include "host_window.h"
#include "gba_bios.h"
#include <fstream>
#include <functional>
#include <memory>
#include <vector>
#include <array>
#include <string>
#include <chrono>
#include <algorithm>
#if !defined(__EMSCRIPTEN__) && __has_include(<valgrind/callgrind.h>)
#include <valgrind/callgrind.h>

#endif
// ---- virtual partner (P2 inside one game, 2026-11-13) ----
namespace gba { extern std::uint16_t (*g_link_virtual_word)(std::uint16_t master, std::uint16_t slave); extern bool g_link_virtual1; }
namespace gbarecomp { extern unsigned g_session_skip_mask; }
static const std::uint8_t* g_vp_iw = nullptr;
static const std::uint8_t* g_vp_ew = nullptr;     // machine 0 IWRAM
static std::uint16_t g_vp_keys = 0;               // P2 buttons (GBA bits, 1 = pressed)
static int g_vp_mode = 0;                         // 1 check (real slave sent, prediction compared), 2 virtual
static unsigned g_vp_idx = 99, g_vp_frame = 0;
static int g_link_one_req = 0;
static int g_vp_k = -1;
static unsigned g_vp_seq = 0;
static std::uint16_t g_vp_prev = 0, g_vp_pk[6];
static unsigned g_vp_recoff = 0;
static std::uint16_t g_vp_snap_keys = 0, g_vp_snap_pos = 0, g_vp_khist[64];
static unsigned g_vp_kdelay = 2;
static std::uint16_t vp_pos2();
static unsigned long long g_vp_ok = 0, g_vp_bad = 0, g_vp_badw[16];
static std::uint16_t vp_r16(unsigned a) { return static_cast<std::uint16_t>(g_vp_iw[a & 0x7FFF] | (g_vp_iw[(a + 1) & 0x7FFF] << 8)); }
static std::uint32_t vp_r32(unsigned a) { return vp_r16(a) | (static_cast<std::uint32_t>(vp_r16(a + 2)) << 16); }
static unsigned vp_bs(const std::uint16_t* w) { unsigned s = 0; for (int k = 0; k < 6; ++k) if (k != 1) s += (w[k] & 0xff) + (w[k] >> 8); return s; }
static std::uint16_t vp_pos2() {   // P2's hero position low bytes (obj+0xAE x, obj+0xB2 y), 0 with no hero
    const std::uint32_t h = vp_r32(0x03003C00 + 0x1AC);
    if (h >> 24 != 2 && h >> 24 != 3) return 0;
    auto rd = [](std::uint32_t a) -> std::uint8_t { return a >> 24 == 3 ? g_vp_iw[a & 0x7FFF] : g_vp_ew[a & 0x3FFFF]; };
    return static_cast<std::uint16_t>(rd(h + 0xAE) | (rd(h + 0xB2) << 8));
}
static std::uint16_t vp_word(std::uint16_t m0, std::uint16_t real) {
    std::uint16_t m = m0;
    {   // P2's packet is built when the master builds its next one: snapshot P2's buttons and position then
        static std::uint16_t last_next = 0xFFFF; const std::uint16_t nx = vp_r16(0x030069C0);
        if (nx != last_next) { last_next = nx; g_vp_snap_keys = g_vp_khist[(g_vp_frame + 64 - g_vp_kdelay) & 63]; g_vp_snap_pos = vp_pos2(); }
    }
    // Handshake: the master repeats c0de until it hears c0de, then babe until babe, then beef; the client answers
    // with the master's previous word (beef when idle). The 6-word message follows on the transfer after beef.
    static std::uint16_t prev2 = 0;
    std::uint16_t p = real;
    if (g_vp_k < 0 && g_vp_prev == 0xBEEF && prev2 == 0xBABE) g_vp_k = 0;
    if (g_vp_k < 0) {
        p = (g_vp_prev == 0xC0DE || g_vp_prev == 0xBABE) ? g_vp_prev : 0xBEEF;
        g_vp_idx = 0;
    } else {
        const int k = g_vp_k;
        g_vp_idx = 5 + k;
        if (k == 0) {
            // master packet in flight (word 0 known now); the rest from machine 0's send buffer
            std::uint16_t mp[6]; mp[0] = m; for (int j = 1; j < 6; ++j) mp[j] = vp_r16(0x03006D14 + 2 * j);
            for (int j = 0; j < 6; ++j) g_vp_pk[j] = 0;
            const unsigned ty = m & 0xff; unsigned pty = 0x13;
            if (ty == 0x14 || ty == 0x15) {   // hero record exchange at a level start: P2's 0x70-byte record, 8 bytes a message
                if (ty == 0x14) g_vp_recoff = 0;
                pty = ty;
                for (int j = 0; j < 4; ++j) g_vp_pk[2 + j] = vp_r16(0x030055C0 + g_vp_recoff + 2 * j);
                g_vp_recoff += 8;
            } else if (ty == 3) {              // host's seed message -> client answers type 1, no payload
                pty = 1;
            } else if (ty == 0x2d) {           // both games send it; byte 5 = sender's player number
                pty = ty; for (int j = 2; j < 6; ++j) g_vp_pk[j] = mp[j];
                g_vp_pk[2] = static_cast<std::uint16_t>((mp[2] & 0x00ff) | 0x0100);
            } else if (ty == 6) {              // both games send it with the same payload
                pty = ty; for (int j = 2; j < 6; ++j) g_vp_pk[j] = mp[j];
            } else {                           // anything else (0x13 buttons, P1's menus 0x01/0x34): P2 just plays on
                g_vp_pk[2] = static_cast<std::uint16_t>(0xFC00 | (g_vp_snap_keys & 0x3ff));
                g_vp_pk[3] = g_vp_snap_pos;
            }
            if (g_vp_mode == 2) g_vp_seq = (g_vp_seq + 1) & 0xff;
            else g_vp_seq = real >> 8;     // follow the real second game's own counter until the stand-in takes over
            g_vp_pk[0] = static_cast<std::uint16_t>(pty | g_vp_seq << 8);
            g_vp_pk[1] = static_cast<std::uint16_t>(mp[1] + vp_bs(mp) - vp_bs(g_vp_pk));
        }
        p = g_vp_pk[k];
        if (++g_vp_k == 6) g_vp_k = -1;
    }
    prev2 = g_vp_prev; g_vp_prev = m0;
    { static const int rf = std::getenv("ROTK_VP_RAW") ? std::atoi(std::getenv("ROTK_VP_RAW")) : 0; if (rf && g_vp_frame >= (unsigned)rf && g_vp_frame < (unsigned)rf + 12) std::fprintf(stderr, "[raw] f%u idx%u %04x %04x pred %04x\n", g_vp_frame, g_vp_idx, m0, real, p); }
    if (g_vp_mode == 1) {
        if (p == real) ++g_vp_ok; else { ++g_vp_bad; ++g_vp_badw[std::min(g_vp_idx, 15u)];
            static int shown = 0; if (g_vp_frame > 1700 && shown++ < 120) std::fprintf(stderr, "[vp] f%u idx%u master %04x real %04x pred %04x\n", g_vp_frame, g_vp_idx, m, real, p); }
        return real;
    }
    return g_vp_mode == 2 ? p : real;   // mode 3: only follow the stream (so the stand-in can take over at any frame)
}
// Per frame, before run_frame: machine 0's memory, P2's buttons (history for the 2-frame build delay).
static void vp_frame(gbarecomp::GbaMultiplayerSession& S, std::uint16_t p2keys, unsigned f) {
    if (!g_vp_mode) { g_vp_mode = 3; gba::g_link_virtual_word = vp_word; }
    g_vp_iw = S.machine(0).bus.iwram_ptr(); g_vp_ew = S.machine(0).bus.ewram_ptr();
    g_vp_keys = p2keys; g_vp_frame = f; g_vp_khist[f & 63] = p2keys;
}
// One game for both heroes: the second game stops and the stand-in answers for it (local P2 only, never online).
static bool vp_take_over() {
    if (g_vp_mode == 2) return true;
    if (g_vp_mode != 3 || g_vp_k >= 0) return false;   // not inside a message
    g_vp_mode = 2; gba::g_link_virtual1 = true; gbarecomp::g_session_skip_mask = 2;
    return true;
}

// A hero's 0x70-byte save record, built by the game's own builder (0x0803C6CC) inside game g for player pl
// (-1 = the game's own player). In one-game play P2 has no game of its own, so P2's save comes from P1's game.
// Runs through the interpreter between frames; game g's memory, registers and clock are all put back after.
static int vp_record(gbarecomp::GbaMultiplayerSession& S, int g, int pl, std::uint8_t* out) {
    auto& m = S.machine(g & 1);
    std::uint8_t* iw = m.bus.iwram_ptr(); std::uint8_t* ew = m.bus.ewram_ptr();
    std::vector<std::uint8_t> civ(iw, iw + 0x8000), cew(ew, ew + 0x40000);
    gbarecomp::RuntimeArmContext saved; gbarecomp::runtime_capture_arm_context(saved);
    gbarecomp::RuntimeTimingContext tsaved; gbarecomp::runtime_capture_timing_context(tsaved);
    gba::GbaBus* sbus = gbarecomp::active_bus(); gba::GbaPpu* sppu = gbarecomp::active_ppu();
    gbarecomp::runtime_restore_arm_context(m.execution); gbarecomp::runtime_restore_timing_context(m.timing);
    gbarecomp::set_active_bus(&m.bus); gbarecomp::set_active_ppu(&m.ppu);
    gbarecomp::runtime_session_execution(true);   // the clock only counts; no device or IRQ runs
    std::uint32_t sp = g_cpu.R[13] & ~7u;
    if (sp >> 24 != 3 || (sp & 0xFFFFFF) < 0x6000) sp = 0x03007C00;
    const std::uint32_t dst = sp - 0x100, stop = 0x03007FF0u;
    auto r32 = [&](std::uint32_t a) { a &= 0x7FFF; return iw[a] | iw[a + 1] << 8 | iw[a + 2] << 16 | std::uint32_t(iw[a + 3]) << 24; };
    if (pl >= 0) iw[0x3F59] = static_cast<std::uint8_t>(pl);
    g_cpu.R[0] = dst; g_cpu.R[1] = r32(0x03004174); g_cpu.R[13] = dst - 0x20; g_cpu.R[14] = stop | 1u;
    g_cpu.cpsr |= CPSR_T_BIT | CPSR_I_BIT;
    runtime_call_push_return(stop | 1u);   // a caller frame, so the interpreter runs the whole call
    int ok = 0;
    try { ok = runtime_bridge_interpret(0x0803C6CCu, true, stop, 4000000u); } catch (...) { ok = 0; }
    if (ok && out) std::memcpy(out, iw + (dst & 0x7FFF), 0x70);
    gbarecomp::runtime_session_execution(false);
    if (std::getenv("ROTK_VP_RECDIFF")) {   // test: which memory the builder touched (besides its stack)
        for (unsigned i = 0; i < 0x8000; ++i) if (iw[i] != civ[i] && (i < (dst & 0x7FFF) - 0x200 || i >= (dst & 0x7FFF) + 0x100)) std::fprintf(stderr, "[recdiff] iw %04x %02x->%02x\n", i, civ[i], iw[i]);
        for (unsigned i = 0; i < 0x40000; ++i) if (ew[i] != cew[i]) std::fprintf(stderr, "[recdiff] ew %05x %02x->%02x\n", i, cew[i], ew[i]);
    }
    std::memcpy(iw, civ.data(), civ.size()); std::memcpy(ew, cew.data(), cew.size());
    gbarecomp::runtime_restore_arm_context(saved); gbarecomp::runtime_restore_timing_context(tsaved);
    gbarecomp::set_active_bus(sbus); gbarecomp::set_active_ppu(sppu);
    return ok;
}

extern gba::GbaBus* g_session_hook_bus;
extern std::uint64_t g_session_slice_lookahead;
extern "C" int g_session_bridge_misses;
extern "C" unsigned g_session_bridged_misses;
extern "C" int g_web_tick_stats[12];
extern "C" unsigned rotk_link_hash();
namespace gba { extern unsigned g_link_hub_starts; }
extern "C" unsigned g_ws_extra, g_ws_extra_left, g_ws_extra_right, g_ws_view_width, g_ws_active;
void runtime_set_frame_start_hook(std::function<void()>);
void runtime_set_vblank_latch_hook(std::function<void()>);
namespace gbarecomp {
#if defined(GBR_WEB_SINGLE)

[[noreturn]] void runtime_web_run_frames(std::function<bool()> frame);
#endif
}
void rotk_link_setup(gbarecomp::GbaInstance& m);

static std::unique_ptr<gbarecomp::GbaMultiplayerSession> g_link;
extern "C" {
unsigned g_link_p2_keys = 0;
int g_link_turbo = 0;                     // extra game frames per picture (fast start)            // set by the page every frame
int g_link_on = 0;
unsigned g_link_frames = 0;
unsigned g_link_level = 0;              // nonzero: the level both games start from the path screen (82 = Moria)
}
// Online play (Jordan, 2026-11-08: online games in Wide). Each player's page runs both games and the pages
// trade only buttons (lockstep, like the Classic online game). ROTK_LINK_NET=1: frames run only when the page
// hands over both players' buttons for that frame (rotk_link_push); ROTK_LINK_SHOW picks the game that is shown
// and heard (0 host, 1 guest). Both games then run in full (no quiet mixer) so both pages stay byte-identical.
static int g_link_net = 0;
static unsigned g_link_show = 0;
static std::vector<std::array<std::uint16_t, 2>> g_net_q;
static std::size_t g_net_head = 0;
// v180 (Jordan, 2026-11-16: "all updates to affect online and offline"): the page's own changes to game memory
// (free-angle stick, HD Backpack, hooks...) travel with the buttons. Before each picture the engine compares both
// games' RAM with how the last frame left it: whatever differs was written by the page. Those bytes are put back and
// handed to the page (rotk_link_outbox), which sends them with its next frame's buttons; both pages then write them
// (rotk_link_op) right before that frame runs, so the two pages stay byte-identical.
struct NetOp { std::uint32_t a; std::uint8_t v, g, kind; };   // a: GBA address; g: bit 0 game 0, bit 1 game 1; kind 0 set, 1 or
static std::vector<std::vector<NetOp>> g_net_ops;              // with g_net_q, one list per queued frame
static std::vector<NetOp> g_net_pending, g_net_out;
static std::vector<std::uint8_t> g_net_snap;                   // [game][iwram 0x8000, ewram 0x40000]
static bool g_net_snap_ok = false;
static std::uint8_t* net_mem(unsigned g, std::uint32_t a) {
    if (!g_link) return nullptr;
    auto& bus = g_link->machine(g & 1).bus;
    if ((a >> 24) == 3) return bus.iwram_ptr() + (a & 0x7fff);
    if ((a >> 24) == 2) return bus.ewram_ptr() + (a & 0x3ffff);
    return nullptr;
}
static void net_apply(const std::vector<NetOp>& ops) {
    for (const auto& o : ops) for (unsigned g = 0; g < 2; ++g) if (o.g & (1u << g)) {
        if (std::uint8_t* m = net_mem(g, o.a)) { if (o.kind == 1) *m |= o.v; else *m = o.v; }
    }
}
static void net_take_page_writes() {
    if (!g_link || !g_net_snap_ok) return;
    constexpr std::size_t IW = 0x8000, EW = 0x40000;
    for (unsigned g = 0; g < 2; ++g) {
        auto& bus = g_link->machine(g).bus;
        std::uint8_t* regs[2] = {bus.iwram_ptr(), bus.ewram_ptr()};
        const std::size_t len[2] = {IW, EW}; const std::uint32_t base[2] = {0x03000000u, 0x02000000u};
        std::uint8_t* snap = g_net_snap.data() + g * (IW + EW);
        for (int r = 0; r < 2; ++r) {
            std::uint8_t* m = regs[r]; std::uint8_t* s = snap + (r ? IW : 0);
            for (std::size_t o = 0; o < len[r]; o += 64) {
                if (std::memcmp(m + o, s + o, 64) == 0) continue;
                for (std::size_t b = o; b < o + 64; ++b) if (m[b] != s[b]) {
                    if (g_net_out.size() < 65536) g_net_out.push_back({static_cast<std::uint32_t>(base[r] + b), m[b], static_cast<std::uint8_t>(1u << g), 0});
                    m[b] = s[b];
                }
            }
        }
    }
}
static void net_snapshot() {
    if (!g_link) return;
    constexpr std::size_t IW = 0x8000, EW = 0x40000;
    g_net_snap.resize(2 * (IW + EW));
    for (unsigned g = 0; g < 2; ++g) {
        auto& bus = g_link->machine(g).bus;
        std::memcpy(g_net_snap.data() + g * (IW + EW), bus.iwram_ptr(), IW);
        std::memcpy(g_net_snap.data() + g * (IW + EW) + IW, bus.ewram_ptr(), EW);
    }
    g_net_snap_ok = true;
}
// The multiplayer path screen only offers story levels; when the page asks for another level,
// swap it in as the path screen hands its choice to the level loader (both games, same frame).
static void link_force_level() {
    static int armed[2] = {0, 0};
    if (!g_link_level || !g_link) return;
    for (unsigned i = 0; i < 2; ++i) {
        std::uint8_t* iw = g_link->machine(i).bus.iwram_ptr();
        const auto rd = [iw](unsigned o) { return iw[o] | (iw[o + 1] << 8) | (iw[o + 2] << 16) | (unsigned(iw[o + 3]) << 24); };
        const unsigned state = rd(0x41B0);
        static const bool dbg = std::getenv("ROTK_LINK_DBG") != nullptr;
        if (dbg && i == 0 && (state == 11 || armed[i])) std::fprintf(stderr, "lvl st=%u sub=%u pend=%u plvl=%u cur8=%u armed=%d\n", state, rd(0x41C0), rd(0x41F0), iw[0x41F8], iw[0x41B8], armed[i]);
        if (state == 11) armed[i] = 600;            // on the path screen: the next level start is ours
        else if (armed[i] > 0) --armed[i];
        if (armed[i] && (rd(0x41F0) & 0x7f) == 1 && iw[0x41F8] && iw[0x41F8] != g_link_level) { iw[0x41F8] = static_cast<std::uint8_t>(g_link_level); }
        if (armed[i] && state == 1 && iw[0x41F8] == g_link_level) armed[i] = std::min(armed[i], 30);
    }
}
static gba::GbaBios g_link_bios;
static std::vector<std::uint8_t> g_link_rom;
// Champions (Phase 4 item 3, 2026-12-24): one stronger foe per region, from a kind the region already has, standing on
// one of the region's own enemy records (docs/findings.md, "special monsters"). The engine finds the record each frame
// in both games (same frame, same result on both online pages), raises the foe's hit points once when it comes alive,
// and makes its drop a champion's: the drop routine 0x0803A6E8 calls rotk_champ_drop_enter() on entry (generated code,
// recomp/link/champpatch.py), which puts the champion row in the kind's drop row (always drops, always equipment,
// always magic) until the next drop; the first kill of each champion (bits kept by the page in the save) also takes
// the higher table entry in the magic roll (0x0803AC1E, rotk_champ_tier). They come back like the camps: the record
// is the game's own and refills when the region loads again.
// Shared with the page (mod RAM, game 0 and 1 alike): EWRAM 0x0203FFB0 u32 first-kill bits (the page ORs the save's in),
// 0x0203FFB4 last kill (id + 1, | 0x80 on a first kill; the page clears it), 0x0203FFB5 champion in view (id + 1).
namespace champ {
struct Def { std::uint8_t slot[2], type, group; std::uint16_t x, y, min_hp; };
static const Def DEFS[] = {
    {{7, 7}, 0x1a, 1, 710, 7645, 300},    // 0 Gorbag of Minas Morgul: the Stairs (his company came up from the Morgul Vale), kind 32
    {{5, 4}, 0x19, 4, 512, 566, 300},     // 1 Shagrat, Captain of the Tower: the Top Room, kind 19
};
constexpr unsigned N = sizeof(DEFS) / sizeof(DEFS[0]);
constexpr std::uint32_t BITS = 0x3FFB0, EVT = 0x3FFB4, SEEN = 0x3FFB5;   // EWRAM offsets
static std::uint32_t obj[2][N];          // each game's champion object (0 = none)
static unsigned lvl[2] = {0, 0};          // each game's level at the last frame
static std::uint8_t okind[2][N];          // its kind (an object slot can be reused by another foe)
static unsigned gone[2][N];               // frames since the record let go of it
static std::uint32_t boosted[2][N], dead[2][N];   // the object given a champion's hit points / beaten, and in which visit
static unsigned boosted_at[2][N], dead_at[2][N], loads[2] = {1, 1};
static bool was_in[2] = {false, false};
static int row_kind = -1;                // kind whose drop row holds the champion row
static std::uint8_t row_saved[8];
static int first_now = 0;
static inline std::uint32_t r32(const std::uint8_t* m, std::uint32_t o) { return m[o] | m[o + 1] << 8 | m[o + 2] << 16 | std::uint32_t(m[o + 3]) << 24; }
static inline std::uint16_t r16(const std::uint8_t* m, std::uint32_t o) { return std::uint16_t(m[o] | m[o + 1] << 8); }
// the cartridge bytes the game reads: the link games share g_link_rom; a 1-player game reads its bus's own
static std::uint8_t* rom() {
    if (g_link) return g_link_rom.empty() ? nullptr : g_link_rom.data();
    auto* b = gbarecomp::active_bus(); return b && b->rom_size() > 0x60000 ? const_cast<std::uint8_t*>(b->rom_ptr()) : nullptr;
}
// each running game's IWRAM and EWRAM: both link games, or the 1-player game
static unsigned games(std::uint8_t* iw[2], std::uint8_t* ew[2]) {
    if (g_link) { for (unsigned g = 0; g < 2; ++g) { iw[g] = g_link->machine(g).bus.iwram_ptr(); ew[g] = g_link->machine(g).bus.ewram_ptr(); } return 2; }
    auto* b = gbarecomp::active_bus(); if (!b) return 0;
    iw[0] = b->iwram_ptr(); ew[0] = b->ewram_ptr(); return iw[0] && ew[0] ? 1 : 0;
}
static void restore_row() {
    if (row_kind >= 0) if (std::uint8_t* R = rom()) std::memcpy(R + 0x57F78 + row_kind * 8, row_saved, 8);
    row_kind = -1; first_now = 0;
}
static void frame() {
    restore_row();
    std::uint8_t* IW[2]; std::uint8_t* EW[2]; const unsigned ng = games(IW, EW);
    std::uint8_t* const R = rom();
    for (unsigned g = 0; g < ng; ++g) {
        std::uint8_t* iw = IW[g]; std::uint8_t* ew = EW[g];
        const unsigned lv = iw[0x4174]; std::uint8_t seen = 0;
        // a visit starts when the game heads for a level (pending level change, 0x41F0) or comes back into play
        const bool in = r32(iw, 0x41B0) == 1 && !(iw[0x41F0] & 0x80); if (in && !was_in[g]) ++loads[g]; was_in[g] = in;
        for (unsigned i = 0; i < N; ++i) {
            const Def& d = DEFS[i]; std::uint32_t o = 0;
            if (r32(iw, 0x41B0) == 1 && (lv == d.slot[0] || lv == d.slot[1])) {
                const std::uint32_t p = r32(iw, 0x3234);
                if ((p >> 24) == 2 && (p & 0x3ffff) < 0x3f000) {
                    const std::uint32_t pb = p & 0x3ffff; const unsigned G = r16(ew, pb);
                    for (unsigned k = 0; k < G && k < 64 && !o; ++k) {
                        const std::uint32_t gb = pb + r16(ew, pb + 2 + 2 * k); if (gb >= 0x3f000) break;
                        const unsigned m = r16(ew, gb);
                        for (unsigned j = 0; j < m && j < 512; ++j) {
                            const std::uint32_t a = gb + r16(ew, gb + 2 + 2 * j); if (a + 20 >= 0x3f000) break;
                            if (ew[a + 8] == d.type && ew[a + 16] == d.group && r16(ew, a + 12) == d.x && r16(ew, a + 14) == d.y) {
                                const std::uint32_t q = r32(ew, a);
                                if ((q >> 24) == 2 && (q & 0x3ffff) + 0x180 < 0x40000) o = q;
                                break;
                            }
                        }
                    }
                }
            }
            // came alive: a champion's hit points, once per object per visit (a visit = the level loaded once), and
            // only while it still has its kind's own hit points (a fresh spawn)
            if (o && !(o == boosted[g][i] && loads[g] == boosted_at[g][i]) && !(o == dead[g][i] && loads[g] == dead_at[g][i])) {
                const std::uint8_t* e = ew + (o & 0x3ffff); const unsigned kind = e[0x61];
                // fresh: its kind's hit points, or up to twice them (2-player games give foes half as many again)
                const unsigned base = kind < 83 && R ? r16(R, 0x57518 + kind * 20 + 6) : 0, now = r16(ew, (o & 0x3ffff) + 0x5A);
                if (base && now >= base && now <= base * 2) {
                    unsigned hp = now * 4; if (hp < d.min_hp) hp = d.min_hp; if (hp > 1500) hp = 1500;
                    ew[(o & 0x3ffff) + 0x5A] = hp & 255; ew[(o & 0x3ffff) + 0x5B] = hp >> 8;
                    boosted[g][i] = o; boosted_at[g][i] = loads[g];
                }
            }
            if (o && o == dead[g][i] && loads[g] == dead_at[g][i]) o = 0;   // beaten this visit: dying, not a champion any more
            // the record lets go of its object as the foe starts dying, frames before the drop: the champion stays
            // known until the region changes or the record holds another object
            if (o) { obj[g][i] = o; okind[g][i] = ew[(o & 0x3ffff) + 0x61]; gone[g][i] = 0; }
            else if (lvl[g] != lv || r32(iw, 0x41B0) != 1 || ++gone[g][i] > 600) obj[g][i] = 0;
            if (o && r16(ew, (o & 0x3ffff) + 0x5A)) seen = static_cast<std::uint8_t>(i + 1);
        }
        ew[SEEN] = seen; ew[SEEN + 1] = static_cast<std::uint8_t>(loads[g]); lvl[g] = lv;   // 0x0203FFB6: visits (tests)
    }
}
}  // namespace champ
extern "C" int rotk_champ_tier() { return champ::first_now; }
// the kill's experience (0x08011A28's two calls that give it): three times as much for a champion, whether its
// drop (which lets go of it) came first or not
extern "C" std::uint32_t rotk_champ_xp(std::uint32_t enemy, std::uint32_t xp) {
    using namespace champ;
    if ((enemy >> 24) != 2) return xp;
    std::uint8_t* IW[2]; std::uint8_t* EW[2]; const unsigned ng = games(IW, EW);
    for (unsigned g = 0; g < ng; ++g) for (unsigned i = 0; i < N; ++i)
        if ((obj[g][i] && obj[g][i] == enemy) || (dead[g][i] == enemy && dead_at[g][i] == loads[g])) {
            for (unsigned h = 0; h < ng; ++h) { EW[h][SEEN + 2] = static_cast<std::uint8_t>(EW[h][SEEN + 2] + 1); EW[h][SEEN + 3] = static_cast<std::uint8_t>(xp); }   // 0x0203FFB7/B8: tests
            return xp * 3;
        }
    return xp;
}
void champ_frame_solo() { if (!g_link) champ::frame(); }   // 1-player games: from the picture callback (rotk_view::frame)
extern "C" void rotk_champ_drop_enter(std::uint32_t enemy) {
    using namespace champ;
    restore_row();
    if ((enemy >> 24) != 2) return;
    std::uint8_t* IW[2]; std::uint8_t* EW[2]; const unsigned ng = games(IW, EW);
    std::uint8_t* const R = rom();
    for (unsigned g = 0; g < ng; ++g) for (unsigned i = 0; i < N; ++i) if (obj[g][i] && obj[g][i] == enemy) {
        std::uint8_t* ew = EW[g];
        const unsigned kind = ew[(enemy & 0x3ffff) + 0x61]; if (kind > 0x52 || !R || kind != okind[g][i]) return;
        std::uint8_t* row = R + 0x57F78 + kind * 8;
        std::memcpy(row_saved, row, 8); row_kind = static_cast<int>(kind);
        row[0] = 45; row[1] = 70; row[2] = 0; row[3] = 100;   // always drops, always equipment, always magic
        const std::uint32_t bit = 1u << i;
        for (unsigned h = 0; h < ng; ++h) {   // every game: same bits, same last kill
            std::uint8_t* e2 = EW[h];
            const std::uint32_t bits = r32(e2, BITS);
            if (h == g) first_now = (bits & bit) ? 0 : 1;
            const std::uint32_t nb = bits | bit;
            e2[BITS] = nb & 255; e2[BITS + 1] = (nb >> 8) & 255; e2[BITS + 2] = (nb >> 16) & 255; e2[BITS + 3] = nb >> 24;
            e2[EVT] = static_cast<std::uint8_t>((i + 1) | (first_now ? 0x80 : 0));
        }
        for (unsigned h = 0; h < ng; ++h) { dead[h][i] = obj[h][i]; dead_at[h][i] = loads[h]; obj[h][i] = 0; }
        return;
    }
}

static std::vector<std::uint8_t> read_all(const char* p) {
    std::ifstream f(p, std::ios::binary);
    return std::vector<std::uint8_t>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

namespace {
const char* env(const char* k, const char* d) { const char* v = std::getenv(k); return v && *v ? v : d; }
void write_ppm(const char* path, const std::uint8_t* rgb, unsigned w, unsigned h) {
    FILE* f = std::fopen(path, "wb"); if (!f) return;
    std::fprintf(f, "P6 %u %u 255\n", w, h); std::fwrite(rgb, 1, w * h * 3, f); std::fclose(f);
}
}

static int run_link(const gbarecomp::RunOptions& opts) {
    using namespace gbarecomp;
    const char* rom_path = env("ROTK_LINK_ROM", "/data/rom.gba");
    const char* bios_path = env("ROTK_LINK_BIOS", "/data/bios.bin");
    const char* sav[2] = {env("ROTK_LINK_SAVE0", "/data/p1.sav"), env("ROTK_LINK_SAVE1", "/data/p2.sav")};
    g_link_rom = read_all(rom_path);
    const auto bios_bytes = read_all(bios_path);
    std::string err;
    if (g_link_rom.empty() || !g_link_bios.load_from_bytes(bios_bytes.data(), bios_bytes.size(), "", &err)) {
        std::fprintf(stderr, "[rotk:link] cannot load rom/bios %s\n", err.c_str()); return 1;
    }
    GbaSessionConfig config;
    for (unsigned port = 0; port < 2; ++port) config.machines.push_back({port, "rotk", opts.builtin_rom_sha1});
    config.links = {{GbaLinkMedium::Cable, {0, 1}}};
    config.input_machines = {0, 1};
    g_link = std::make_unique<GbaMultiplayerSession>(std::move(config));
    auto& S = *g_link;
    S.set_native_slices(true);
    g_session_bridge_misses = std::getenv("ROTK_LINK_STRICT") ? 0 : 1;
    // RotK links in multiplayer mode only (5755+ cycles per transfer).
    g_session_slice_lookahead = std::strtoull(env("ROTK_LINK_LOOKAHEAD", "4096"), nullptr, 0);
    for (unsigned i = 0; i < 2; ++i) {
        auto& m = S.machine(i);
        m.bus.set_bios(&g_link_bios);
        m.bus.set_rom(g_link_rom.data(), g_link_rom.size());
        auto& save = m.bus.save();
        save.configure_eeprom(8192);   // the 64 Kbit chip (v124); an older 512-byte save is its first blocks
        const auto bytes = read_all(sav[i]);
        if (!bytes.empty() && !save.load_eeprom_bytes(bytes.data(), bytes.size()))
            std::fprintf(stderr, "[rotk:link] save %u has the wrong size\n", i);
        save.clear_dirty();
        rotk_link_setup(m);
    }
    g_link_net = std::atoi(env("ROTK_LINK_NET", "0")) != 0;
    g_link_show = std::atoi(env("ROTK_LINK_SHOW", "0")) ? 1u : 0u;
    S.machine(1 - g_link_show).ppu.set_rasterization_enabled(false);
    // Repeat frames keep the last picture instead of being drawn again (2026-11-11). ROTK_REPEAT_SKIP=0 turns it off.
    gba::g_ppu_repeat_skip = std::atoi(env("ROTK_REPEAT_SKIP", "1")) != 0;
    { extern gba::GbaBus* g_link_quiet_bus; g_link_quiet_bus = g_link_net ? nullptr : &S.machine(1).bus; }
    {   // same cold start as the link probe (before the wide view: snapshots refuse it)
        auto cold = S.save_state();
        if (!S.load_state(cold, &err)) { std::fprintf(stderr, "[rotk:link] %s\n", err.c_str()); return 1; }
    }
    auto& m0 = S.machine(g_link_show);   // the game shown and heard on this page
    // Same 4:3 view as solo play.
    ViewGeometry g;
    g.width = std::clamp<std::uint32_t>(std::atoi(env("ROTK_LINK_VW", "0")) ? std::atoi(env("ROTK_LINK_VW", "0")) : opts.max_view_width, 240, opts.max_view_width); g.extra_left = (g.width - 240) / 2; g.extra_right = g.width - 240 - g.extra_left;
    if (opts.view_geometry) opts.view_geometry(&g, 0, 0);
    m0.ppu.set_view_margins(g.extra_left, g.extra_right, g.extra_top, g.extra_bottom);
    g_ws_extra_left = static_cast<unsigned>(m0.ppu.view_extra_left());
    g_ws_extra_right = static_cast<unsigned>(m0.ppu.view_extra_right());
    g_ws_extra = std::max(g_ws_extra_left, g_ws_extra_right);
    g_ws_view_width = m0.ppu.render_width();
    g_ws_active = m0.ppu.view_expanded() ? 1u : 0u;
    if (m0.ppu.view_expanded() && opts.extended_view_init) opts.extended_view_init(m0.ppu.view_extra_left(), m0.ppu.view_extra_right());
    g_session_hook_bus = &m0.bus;
    static FrameSmoother smoother;
    smoother.enabled = std::string(env("GBARECOMP_SMOOTH", "1")) != "0";
#if defined(GBR_WEB_SINGLE)
    smoother.check_every = 8;
#endif
    runtime_set_frame_start_hook([&opts, &m0]() {
        if (!opts.extended_view_frame) return;
        ExtendedViewFrameInfo info{};
        info.frame_count = m0.ppu.frame_count();
        info.state_epoch = 1;
        info.view_width = m0.ppu.render_width();
        info.extra_left = m0.ppu.view_extra_left(); info.extra_right = m0.ppu.view_extra_right();
        info.view_height = m0.ppu.render_height();
        info.extra_top = m0.ppu.view_extra_top(); info.extra_bottom = m0.ppu.view_extra_bottom();
        info.io = m0.bus.io().raw(); info.io_size = gba::GbaIo::kIoSize;
        opts.extended_view_frame(&info);
    });
    runtime_set_vblank_latch_hook([&m0]() {
        auto v = m0.bus.vram_read_view();
        smoother.on_latch(m0.bus.io().read16(0x000), m0.bus.io().raw(), v.data(), v.size(), m0.bus.oam_ptr(), m0.bus.pal_ptr());
    });
    g_link_on = 1;
    static std::vector<std::uint8_t> fb;
    static std::uint64_t last_frame = ~0ull;
    static int16_t audio_buf[2048];
#if defined(GBR_WEB_SINGLE)
    static HostWindow win;
    if (!win.open(3, m0.ppu.render_width(), m0.ppu.render_height(), "RotK 2P", nullptr, false, false, false, false)) return 1;
    runtime_web_run_frames([&m0, &S]() {
        auto ev = win.pump();
        if (ev.quit) return false;
        std::array<std::uint16_t, 2> keys{static_cast<std::uint16_t>(~ev.keyinput & 0x3ff), static_cast<std::uint16_t>(g_link_p2_keys & 0x3ff)};
        // Fast start (page sets g_link_turbo while it drives the menus): several game frames per picture, no sound.
        int reps = 1 + (g_link_turbo > 0 ? (g_link_turbo < 8 ? g_link_turbo : 8) : 0);
        if (g_link_net) { reps = static_cast<int>(std::min<std::size_t>(g_net_q.size() - g_net_head, 6)); net_take_page_writes(); }
        for (int r = 0; r < reps; ++r) {
            if (g_link_net) {
                net_apply(g_net_ops[g_net_head]);
                keys = g_net_q[g_net_head++];
                if (g_net_head == g_net_q.size()) { g_net_q.clear(); g_net_ops.clear(); g_net_head = 0; }
            }
            else { vp_frame(S, keys[1], g_link_frames); if (g_link_one_req && vp_take_over()) g_link_one_req = 0; }
            try { S.run_frame(keys); link_force_level(); champ::frame(); } catch (const std::exception& e) {
                std::fprintf(stderr, "[rotk:link] stopped: %s\n", e.what()); return false;
            }
            ++g_link_frames;
            if (g_link_net && r + 1 == reps) net_snapshot();
            if (r + 1 < reps) for (int b = 0; b < 16; ++b) { std::uint32_t rate = 0; if (!m0.bus.audio().drain_sample_block(audio_buf, 2048, rate)) break; }
        }
        if (m0.ppu.frame_count() != last_frame && m0.ppu.has_latched_framebuffer()) {
            last_frame = m0.ppu.frame_count();
            fb.assign(m0.ppu.latched_framebuffer(), m0.ppu.latched_framebuffer() + m0.ppu.render_bytes());
            smoother.apply(m0.ppu, fb.data(), fb.size());
            {   // play-log counts (in-between / skipped / blended / big moves), like the 1-player engine
                g_web_tick_stats[5] = (int)smoother.mids; g_web_tick_stats[6] = (int)smoother.skipped;
                g_web_tick_stats[7] = (int)smoother.blends; g_web_tick_stats[8] = (int)smoother.incompat;
                g_web_tick_stats[9] = (int)smoother.gaps[1]; g_web_tick_stats[10] = (int)smoother.gaps[2];
                static const bool gdbg = std::getenv("ROTK_GAPS") != nullptr;
                if (gdbg) {   // per-frame pattern: N = new picture, digit = cable transfers this frame
                    static std::string pat; static std::uint64_t gs = 0; static unsigned ls = 0;
                    const std::uint64_t g = smoother.gaps[0] + smoother.gaps[1] + smoother.gaps[2] + smoother.gaps[3];
                    pat += g != gs ? 'N' : '.'; gs = g;
                    const unsigned st = gba::g_link_hub_starts; pat += char('0' + std::min(9u, st - ls)); ls = st;
                    if (pat.size() >= 120) { std::fprintf(stderr, "[pat] %s\n", pat.c_str()); pat.clear(); }
                }
                if (gdbg && (last_frame % 300) == 0) std::fprintf(stderr, "[gaps] %llu/%llu/%llu/%llu\n", (unsigned long long)smoother.gaps[0], (unsigned long long)smoother.gaps[1], (unsigned long long)smoother.gaps[2], (unsigned long long)smoother.gaps[3]);
            }
            win.present(fb.data(), m0.ppu.render_width(), m0.ppu.render_height());
        }
        for (int b = 0; b < 16; ++b) { std::uint32_t rate = 0; const auto n = m0.bus.audio().drain_sample_block(audio_buf, 2048, rate); if (!n) break; win.push_audio_block(audio_buf, n, rate); }
        for (int b = 0; b < 16; ++b) { std::uint32_t rate = 0; if (!S.machine(1 - g_link_show).bus.audio().drain_sample_block(audio_buf, 2048, rate)) break; }
        return true;
    });
#else
    // Headless test: ROTK_LINK_FRAMES frames, buttons from ROTK_LINK_INPUTS ("frame k0 k1" rows),
    // pictures of machine 0 into ROTK_LINK_DUMP every ROTK_LINK_DUMP_EVERY frames.
    const unsigned frames = std::atoi(env("ROTK_LINK_FRAMES", "600"));
    std::vector<std::array<unsigned, 3>> rows;
    if (const char* p = std::getenv("ROTK_LINK_INPUTS")) { std::ifstream f(p); unsigned a, b, c; while (f >> a >> b >> c) rows.push_back({a, b, c}); }
    g_link_level = std::atoi(env("ROTK_LINK_LEVEL", "0"));
    const char* dump = std::getenv("ROTK_LINK_DUMP");
    const unsigned every = std::atoi(env("ROTK_LINK_DUMP_EVERY", "60"));
    std::size_t ri = 0; std::array<std::uint16_t, 2> keys{0, 0};
    // ROTK_LINK_AUTO="p1slot,p2slot": the page's boot (title -> Multiplayer -> Load Game -> path screen) run here,
    // then a fight bot for both heroes (attack + walk in a square, HP kept full) and a speed report every 300
    // frames: host ms per game frame, object count (speed test for big Helm's Deep fights, 2026-11-11).
    int auto_p[2] = {-1, -1};
    if (const char* a = std::getenv("ROTK_LINK_AUTO")) std::sscanf(a, "%d,%d", &auto_p[0], &auto_p[1]);
    const auto iwr = [&S](unsigned i, unsigned o) { const std::uint8_t* iw = S.machine(i).bus.iwram_ptr(); return iw[o] | (iw[o + 1] << 8) | (iw[o + 2] << 16) | (unsigned(iw[o + 3]) << 24); };
    const auto iw8 = [&S](unsigned i, unsigned o) { return unsigned(S.machine(i).bus.iwram_ptr()[o]); };
    struct Press { unsigned k0, k1, hold, after; };
    std::vector<Press> presses; unsigned press_t = 0, phase = 0, phase_t = 0, tries = 0, level_f = 0;
    auto tw = std::chrono::steady_clock::now(); unsigned tw_f = 0;
    const auto auto_keys = [&](unsigned f) -> std::array<std::uint16_t, 2> {
        if (!presses.empty()) {
            Press& p = presses.front();
            if (press_t == 0) press_t = f;
            const unsigned d = f - press_t;
            if (d < p.hold) return {static_cast<std::uint16_t>(p.k0), static_cast<std::uint16_t>(p.k1)};
            if (d >= p.hold + p.after) { presses.erase(presses.begin()); press_t = 0; }
            return {0, 0};
        }
        const unsigned s0 = iwr(0, 0x41B0) & 255, s1 = iwr(1, 0x41B0) & 255;
        if (phase == 0) {   // title menu: both cursors to Multiplayer (2), A
            if (s0 != 5 || s1 != 5 || iw8(0, 0x41C0) != 2 || iw8(1, 0x41C0) != 2) return {0, 0};
            if (!phase_t) phase_t = f;
            if (f - phase_t < 60) return {0, 0};
            const unsigned c0 = iw8(0, 0x41B8), c1 = iw8(1, 0x41B8);
            if (c0 == 2 && c1 == 2) { presses.push_back({1, 1, 6, 60}); phase = 1; phase_t = 0; return {0, 0}; }
            const auto mv = [](unsigned c) { return c < 2 ? 128u : c > 2 ? 64u : 0u; };
            presses.push_back({mv(c0), mv(c1), 4, 24}); return {0, 0};
        }
        if (phase == 1) {   // Load Game: cursors to the slots (2x2 grid), A
            if (s0 != 9 || s1 != 9) return {0, 0};
            if (!phase_t) phase_t = f;
            if (f - phase_t < 120) return {0, 0};
            const unsigned c[2] = {iw8(0, 0x41BC), iw8(1, 0x41BC)};
            if (int(c[0]) == auto_p[0] && int(c[1]) == auto_p[1]) { presses.push_back({1, 1, 4, 60}); phase = 2; phase_t = f; return {0, 0}; }
            const auto mv = [&](unsigned i) { const unsigned w = unsigned(auto_p[i]); return (c[i] & 1) != (w & 1) ? (w & 1 ? 16u : 32u) : (c[i] >> 1) != (w >> 1) ? (w >> 1 ? 128u : 64u) : 0u; };
            if (++tries > 20) { std::fprintf(stderr, "[auto] slots failed\n"); phase = 9; }
            presses.push_back({mv(0), mv(1), 4, 20}); return {0, 0};
        }
        if (phase == 2) {   // path screen: P1 presses A until both games are in the level
            if (s0 == 1 && s1 == 1 && f - phase_t > 200) { phase = 3; level_f = f; std::fprintf(stderr, "[auto] in level %u at frame %u\n", iw8(0, 0x41F8), f); return {0, 0}; }
            if (s0 == 9 && s1 == 9 && iw8(0, 0x41C0) == 0 && iw8(1, 0x41C0) == 0 && f - phase_t > 120) { phase_t = f; presses.push_back({1, 1, 6, 60}); return {0, 0}; }
            if (s0 == 11 && f % 240 == 0) presses.push_back({1, 0, 4, 90});
            return {0, 0};
        }
        if (phase == 3) {   // fight: HP full, attack, walk a slow square
            // ROTK_LINK_POKES="after:addr:value;...": 32-bit RAM writes into both games, frames after the level start
            // (e.g. the test-only spawn ROM from tools/engine/build_spawntest.py for a bigger fight).
            static std::vector<std::array<unsigned, 3>> pokes = [] {
                std::vector<std::array<unsigned, 3>> v; const char* e = std::getenv("ROTK_LINK_POKES");
                for (const char* q = e; q && *q;) { unsigned a, b, c; int n = 0; if (std::sscanf(q, "%u:%x:%x%n", &a, &b, &c, &n) < 3) break; v.push_back({a, b, c}); q += n; if (*q == ';') ++q; }
                return v; }();
            for (const auto& pk : pokes) if (pk[0] == f - level_f) for (unsigned m = 0; m < 2; ++m) {
                std::uint8_t* b = pk[1] >> 24 == 2 ? S.machine(m).bus.ewram_ptr() + (pk[1] & 0x3FFFF) : S.machine(m).bus.iwram_ptr() + (pk[1] & 0x7FFF);
                for (int k = 0; k < 4; ++k) b[k] = static_cast<std::uint8_t>(pk[2] >> (8 * k));
            }
            for (unsigned m = 0; m < 2; ++m) for (unsigned pl = 0; pl < 2; ++pl) {
                const unsigned h = iwr(m, 0x3C00 + 0x1AC * pl);
                if (h >> 24 == 2) { std::uint8_t* e = S.machine(m).bus.ewram_ptr() + (h - 0x02000000u) + 0x5A; e[0] = 0x2C; e[1] = 0x01; }
            }
            const unsigned t = f - level_f;
            static const unsigned dirs[4] = {16, 128, 32, 64};
            const unsigned d0 = dirs[(t / 90) % 4], d1 = dirs[(t / 90 + 2) % 4];
            const unsigned atk = (t % 12) < 4 ? 2u : 0u;
            return {static_cast<std::uint16_t>(((t % 180) < 60 ? d0 : 0) | atk), static_cast<std::uint16_t>(((t % 180) < 60 ? d1 : 0) | atk)};
        }
        return {0, 0};
    };
#if defined(ROTK_OLD_RUNTIME)
#define RS_COUNT(x) 0ull
#else
#define RS_COUNT(x) (unsigned long long)m0.ppu.repeat_frames_##x
#endif
    const auto t0 = std::chrono::steady_clock::now();
    unsigned mids = 0;
    for (unsigned f = 0; f < frames; ++f) {
        while (ri < rows.size() && rows[ri][0] == f) { keys = {static_cast<std::uint16_t>(rows[ri][1]), static_cast<std::uint16_t>(rows[ri][2])}; ++ri; }
        if (auto_p[0] >= 0) keys = auto_keys(f);
        // ROTK_P1PRESS="frame:keys(hex):frames;...": hold P1 buttons (menu tests)
        if (const char* pp = std::getenv("ROTK_P1PRESS")) { for (const char* q = pp; *q;) { unsigned a0, kk, d; int n = 0; if (std::sscanf(q, "%u:%x:%u%n", &a0, &kk, &d, &n) < 3) break; if (f >= a0 && f < a0 + d) keys[0] = static_cast<std::uint16_t>(kk); q += n; if (*q == ';') ++q; } }
        if (const char* vm = std::getenv("ROTK_VP")) { if (!g_vp_mode) { g_vp_mode = vm[0] == 'v' ? 2 : 1; gba::g_link_virtual_word = vp_word; }
            vp_frame(S, keys[1], f); g_vp_kdelay = std::atoi(env("ROTK_VP_KD", "2"));
            static const unsigned vp_at = std::atoi(env("ROTK_VP_AT", "0"));
            if (f % 150 == 0) { auto pos = [&](int pl) { const std::uint32_t h = vp_r32(0x03003C00 + 0x1AC * pl); if (h >> 24 != 2) return std::string("-"); const std::uint8_t* e = g_vp_ew + (h & 0x3FFFF);
                    char b[40]; std::snprintf(b, sizeof b, "%d,%d", e[0xAE] | e[0xAF] << 8, e[0xB2] | e[0xB3] << 8); return std::string(b); };
                std::fprintf(stderr, "[vp] f%u P1 %s P2 %s sub %u state %u\n", f, pos(0).c_str(), pos(1).c_str(), g_vp_iw[0x41C0], g_vp_iw[0x41B0]); }
            if (vp_at && f >= vp_at && g_vp_mode == 1) { g_vp_mode = 3; if (vp_take_over())
                std::fprintf(stderr, "[vp] f%u second game switched off (ok %llu bad %llu so far)\n", f, g_vp_ok, g_vp_bad); else g_vp_mode = 1; } }
        if (const char* rq = std::getenv("ROTK_VP_REC")) { static const unsigned rf = std::atoi(rq); if (f == rf) {
            std::uint8_t a[0x70], b[0x70], c[0x70]; const int oa = vp_record(S, 0, 1, a), ob = vp_record(S, 1, -1, b), oc = vp_record(S, 0, -1, c);
            std::fprintf(stderr, "[rec] f%u built %d %d %d; P2 from game 0 vs game 1:", f, oa, ob, oc); int nd = 0;
            for (int i = 0; i < 0x70; ++i) if (a[i] != b[i]) { ++nd; std::fprintf(stderr, " %02x:%02x/%02x", i, a[i], b[i]); }
            std::fprintf(stderr, " (%d differ)\n[rec] P1 own vs saved slot:", nd);
            const std::uint8_t* iw0 = S.machine(0).bus.iwram_ptr(); const unsigned so = 0x5630 + iw0[0x41BC] * 0x70; nd = 0;
            for (int i = 0; i < 0x70; ++i) if (c[i] != iw0[so + i]) ++nd;
            std::fprintf(stderr, " %d differ\n[rec] a:", nd); for (int i = 0; i < 0x70; ++i) std::fprintf(stderr, "%02x", a[i]); std::fprintf(stderr, "\n"); } }
        S.run_frame(keys); link_force_level(); champ::frame();
#if !defined(__EMSCRIPTEN__) && __has_include(<valgrind/callgrind.h>)
        if (auto_p[0] >= 0 && phase == 3) {   // profile only frames [ROTK_PROF_FROM, +ROTK_PROF_N) after the level start
            static const unsigned pf = std::atoi(env("ROTK_PROF_FROM", "600")), pn = std::atoi(env("ROTK_PROF_N", "120"));
            if (f - level_f == pf) CALLGRIND_START_INSTRUMENTATION;
            if (f - level_f == pf + pn) { CALLGRIND_STOP_INSTRUMENTATION; CALLGRIND_DUMP_STATS; }
        }
#endif
        if (auto_p[0] >= 0 && phase == 3 && (f - level_f) % 300 == 0) {
            const auto now = std::chrono::steady_clock::now();
            int objs = 0;
            for (unsigned o = iwr(0, 0x2420); o >> 24 == 2 && objs < 400; ++objs) { const std::uint8_t* e = S.machine(0).bus.ewram_ptr() + (o - 0x02000000u); o = e[0] | (e[1] << 8) | (e[2] << 16) | (unsigned(e[3]) << 24); }
            if (tw_f) std::printf("[speed] frames %u-%u: %.2f ms/frame (%.1f fps) objects=%d state=%u/%u lvl=%u gameframe=%u skipped=%llu drawn=%llu redrawn=%llu hash=%08x\n", tw_f, f,
                std::chrono::duration<double, std::milli>(now - tw).count() / (f - tw_f), (f - tw_f) * 1000.0 / std::chrono::duration<double, std::milli>(now - tw).count(), objs,
                iwr(0, 0x41B0) & 255, iwr(1, 0x41B0) & 255, iw8(0, 0x41F8), iwr(0, 0x41A4), RS_COUNT(skipped), RS_COUNT(drawn), RS_COUNT(redrawn), rotk_link_hash());
            std::fflush(stdout);
            tw = now; tw_f = f;
        }
        if (const char* md = std::getenv("ROTK_LINK_MEMDUMP")) { const unsigned a0 = std::atoi(env("ROTK_LINK_MEMDUMP_FROM", "2000")), n = std::atoi(env("ROTK_LINK_MEMDUMP_N", "8"));
            if (f >= a0 && f < a0 + n) for (int i = 0; i < 2; ++i) { char p[512]; std::snprintf(p, sizeof p, "%s/m%d_f%05u.bin", md, i, f); if (FILE* o = std::fopen(p, "wb")) { std::fwrite(S.machine(i).bus.iwram_ptr(), 1, 0x8000, o); std::fwrite(S.machine(i).bus.ewram_ptr(), 1, 0x40000, o); std::fclose(o); } } }
        if (m0.ppu.has_latched_framebuffer()) {
            fb.assign(m0.ppu.latched_framebuffer(), m0.ppu.latched_framebuffer() + m0.ppu.render_bytes());
            if (smoother.apply(m0.ppu, fb.data(), fb.size())) ++mids;
            if (dump && every && f % every == 0) {
                char p[512]; std::snprintf(p, sizeof p, "%s/f%05u.ppm", dump, f);
                write_ppm(p, fb.data(), m0.ppu.render_width(), m0.ppu.render_height());
            }
        }
        for (unsigned i = 0; i < 2; ++i) for (int b = 0; b < 16; ++b) { std::uint32_t rate = 0; if (!S.machine(i).bus.audio().drain_sample_block(audio_buf, 2048, rate)) break; }
    }
    const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    if (g_vp_mode) { std::fprintf(stderr, "[vp] ok %llu bad %llu by idx:", g_vp_ok, g_vp_bad); for (int k = 0; k < 16; ++k) if (g_vp_badw[k]) std::fprintf(stderr, " %d:%llu", k, g_vp_badw[k]); std::fprintf(stderr, "\n"); }
    std::printf("link frames=%u ms=%.0f fps=%.1f mids=%u size=%ux%u lvl0=%u lvl1=%u\n", frames, ms, frames * 1000.0 / ms, mids,
                m0.ppu.render_width(), m0.ppu.render_height(), m0.bus.iwram_ptr()[0x41F8], S.machine(1).bus.iwram_ptr()[0x41F8]);
    for (unsigned i = 0; i < 2; ++i) if (const char* out = std::getenv(i ? "ROTK_LINK_OUT1" : "ROTK_LINK_OUT0")) {
        const auto b = S.machine(i).bus.save().eeprom_bytes();
        std::FILE* fo = std::fopen(out, "wb"); if (fo) { std::fwrite(b.data(), 1, b.size(), fo); std::fclose(fo); }
    }
#endif
    return 0;
}

#ifdef ROTK_CARDS
// Card checks, engine side (test builds only, Phase 1.5 2026-12-03): who wrote each 64-byte card of each game's memory.
#include "rotk-cards.h"
static rotk_cards::Observer g_rotk_cards[2];
extern "C" {
int rotk_cards_on(int on) {   // install (1) or remove (0) the observers; returns how many games got one
    int n = 0;
    for (int i = 0; i < 2; ++i) {
        gba::GbaBus* b = g_link ? &g_link->machine(i).bus : (i == 0 ? gbarecomp::active_bus() : nullptr);
        if (!b) continue; b->set_write_observer(on ? &g_rotk_cards[i] : nullptr); ++n; }
    return n;
}
const void* rotk_cards_table(int i) { return g_rotk_cards[i & 1].table; }
unsigned rotk_cards_size() { return sizeof(g_rotk_cards[0].table); }
unsigned rotk_cards_dropped(int i) { return g_rotk_cards[i & 1].dropped; }
}
#endif

// Page access (web build): each game's memory and save.
extern "C" {
const std::uint8_t* rotk_link_iwram(int i) { return g_link ? g_link->machine(i & 1).bus.iwram_ptr() : nullptr; }
const std::uint8_t* rotk_link_ewram(int i) { return g_link ? g_link->machine(i & 1).bus.ewram_ptr() : nullptr; }
// v280 per-region loading: the cartridge both games read (one shared buffer), so the page can put a region's data in.
std::uint8_t* rotk_link_rom(unsigned* size) { if (size) *size = static_cast<unsigned>(g_link_rom.size()); return g_link_rom.empty() ? nullptr : g_link_rom.data(); }
void rotk_link_level(unsigned level) { g_link_level = level & 0xff; }
// Online: queue one frame's buttons (GBA bits, 1 = pressed) for both games; returns frames waiting.
int rotk_link_push(unsigned k0, unsigned k1) {
    g_net_q.push_back({static_cast<std::uint16_t>(k0 & 0x3ff), static_cast<std::uint16_t>(k1 & 0x3ff)});
    g_net_ops.push_back(std::move(g_net_pending)); g_net_pending.clear();
    return static_cast<int>(g_net_q.size() - g_net_head);
}
// Online (v180): one memory write for the next frame pushed (both pages call it alike): games g (bit 0/1), GBA address
// a, byte v, kind 0 = set, 1 = or.
void rotk_link_op(unsigned g, unsigned a, unsigned v, unsigned kind) { g_net_pending.push_back({a, static_cast<std::uint8_t>(v), static_cast<std::uint8_t>(g & 3), static_cast<std::uint8_t>(kind & 1)}); }
// Online (v180): the page's own writes since the last frame, taken back out of the games: up to max entries of
// 8 bytes (u32 address, u8 value, u8 games) into out; returns how many.
int rotk_link_outbox(std::uint8_t* out, int max) {
    const int n = static_cast<int>(std::min<std::size_t>(g_net_out.size(), static_cast<std::size_t>(max > 0 ? max : 0)));
    for (int i = 0; i < n; ++i) { const auto& o = g_net_out[i]; std::memcpy(out + 8 * i, &o.a, 4); out[8 * i + 4] = o.v; out[8 * i + 5] = o.g; out[8 * i + 6] = 0; out[8 * i + 7] = 0; }
    g_net_out.erase(g_net_out.begin(), g_net_out.begin() + n);
    return n;
}
// Page: P2 is in the level -> run both heroes in one game from now on (the stand-in takes over at a message boundary).
void rotk_link_one() { g_link_one_req = 1; }
int rotk_link_is_one() { return g_vp_mode == 2; }
// One-game play: P2's save record (0x70 bytes, as in RAM) built from P1's game; 1 when built.
int rotk_link_p2_record(std::uint8_t* out) { return g_link && g_vp_mode == 2 ? vp_record(*g_link, 0, 1, out) : 0; }
int rotk_link_queued() { return static_cast<int>(g_net_q.size() - g_net_head); }
// Online: hash of both games' work RAM, compared between the two pages now and then (out of step = different).
unsigned rotk_link_hash() {
    if (!g_link) return 0;
    std::uint32_t h = 2166136261u;
    for (unsigned i = 0; i < 2; ++i) {
        const std::uint8_t* iw = g_link->machine(i).bus.iwram_ptr(); const std::uint8_t* ew = g_link->machine(i).bus.ewram_ptr();
        for (unsigned o = 0; o < 0x8000; ++o) h = (h ^ iw[o]) * 16777619u;
        for (unsigned o = 0; o < 0x40000; o += 4) h = (h ^ (ew[o] | ew[o + 1] << 8 | ew[o + 2] << 16 | unsigned(ew[o + 3]) << 24)) * 16777619u;
    }
    return h;
}
// Copies game i's save (8 KB, the 64 Kbit chip; padded with 0xFF if smaller) into out; returns 1 if it changed
// since the last call for that game.
int rotk_link_save(int i, std::uint8_t* out) {
    if (!g_link) return -1;
    auto& s = g_link->machine(i & 1).bus.save();
    const auto b = s.eeprom_bytes();
    const std::size_t n = std::min<std::size_t>(b.size(), 8192);
    std::memcpy(out, b.data(), n);
    if (n < 8192) std::memset(out + n, 0xFF, 8192 - n);
    const bool dirty = s.dirty(); s.clear_dirty();
    return dirty ? 1 : 0;
}
}
int main(int argc, char** argv) {
    static gbarecomp::RunOptions opts;   // static: on the web the main loop outlives main() (wasm EH would destroy a local)
    opts.builtin_game_name = "The Lord of the Rings: The Return of the King (USA, Europe) Modded";
    opts.builtin_rom_sha1 = "dd6d504c587ce487c983968f4f01748457b30ed8";
    opts.max_view_width = 320;
    opts.extended_view_init = rotk_view::install;
    opts.extended_view_frame = rotk_view::frame;
    opts.view_geometry = rotk_view::geometry;
    if (std::getenv("ROTK_LINK")) return run_link(opts);
    { extern void rotk_solo_setup(); rotk_solo_setup(); }   // one engine: the solo game needs the native mixer too
    return gbarecomp::run_game(argc, argv, opts);
}
