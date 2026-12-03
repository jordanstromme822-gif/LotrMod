// LotrMod card checks, engine side (Phase 1.5, 2026-12-03). Test builds only (-DROTK_CARDS), included by link_main.cpp.
//
// A bus write observer records, per 64-byte card of game memory, which guest code wrote it: up to 4 writer PCs per card
// with a count each. The writer is the guest R15 (generated code sets it per instruction), else the PC the patched
// recompiler names before every store (ROTK_STORE_PC, recomp/link/cards-engine.patch); DMA writes are 0xD0000000 | channel+1
// (0xD00000F0 | start mode for timed DMA). Installing an observer turns the runtime's direct RAM fast paths off, so
// every CPU store and DMA write reaches it. tools/bytemap/engine_cards.py names the owners (game code or a hook range).
#pragma once
#include <cstdint>
#include <cstring>
#include "gba_bus.h"

extern "C" std::uint32_t g_rotk_store_pc;
extern "C" std::uint32_t g_rotk_dma;

namespace rotk_cards {

// regions, in table order: EWRAM 256 KB, IWRAM 32 KB, palette 1 KB, VRAM 96 KB, OAM 1 KB, other (IO/save, by address>>6 & 1023)
constexpr std::uint32_t kEw = 0, kIw = kEw + 4096, kPal = kIw + 512, kVram = kPal + 16, kOam = kVram + 1536, kDev = kOam + 16,
                        kCards = kDev + 1024, kSlots = 4;
struct Slot { std::uint32_t pc, n; };

class Observer : public gba::BusWriteObserver {
public:
    Slot table[kCards][kSlots];
    std::uint32_t dropped = 0;   // writes whose card already had 4 other writers
    Observer() { std::memset(table, 0, sizeof table); }
    bool on_bus_write(gba::BusWriteRegion region, std::uint32_t off, std::uint32_t addr, std::uint8_t width,
                      std::uint32_t old_value, std::uint32_t new_value) override {
        if (old_value == new_value) return false;   // a store that changes nothing owns nothing
        std::uint32_t card;
        switch (region) {
            case gba::BusWriteRegion::Ewram: card = kEw + (off >> 6); break;
            case gba::BusWriteRegion::Iwram: card = kIw + (off >> 6); break;
            case gba::BusWriteRegion::Pal:   card = kPal + ((off & 0x3ff) >> 6); break;
            case gba::BusWriteRegion::Vram:  card = kVram + ((off >> 6) % 1536); break;
            case gba::BusWriteRegion::Oam:   card = kOam + ((off & 0x3ff) >> 6); break;
            default:
                if ((addr >> 24) == 0x04) return false;   // IO registers: every frame, by design
                card = kDev + ((addr >> 6) & 1023); break;
        }
        // the generated code keeps R15 at the instruction it is running (so does the interpreter, and a BIOS call
        // leaves it at the SWI), which names the writer exactly; ROTK_STORE_PC is the cross-check
        const std::uint32_t who = g_rotk_dma ? (0xD0000000u | g_rotk_dma) : (g_cpu.R[15] ? g_cpu.R[15] : g_rotk_store_pc);
        Slot* s = table[card];
        for (unsigned i = 0; i < kSlots; ++i) {
            if (s[i].n && s[i].pc == who) { ++s[i].n; return false; }
            if (!s[i].n) { s[i].pc = who; s[i].n = 1; return false; }
        }
        ++dropped;
        return false;   // never suppress the store
    }
};

}  // namespace rotk_cards
