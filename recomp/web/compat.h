#pragma once
#ifdef __cplusplus
#include <version>
#include <cstring>
#include <type_traits>
#if !defined(__cpp_lib_bit_cast)
#include <bit>
namespace std {
template <class To, class From>
constexpr To bit_cast(const From& from) noexcept { return __builtin_bit_cast(To, from); }
}
#endif
#endif
#include <cstdlib>
/* LotrMod card checks (recomp/link/rotk-cards.h): the generated code names each store's guest PC in test builds. */
#ifdef __cplusplus
extern "C" unsigned int g_rotk_store_pc;
#else
extern unsigned int g_rotk_store_pc;
#endif
#ifdef ROTK_CARDS
#define ROTK_STORE_PC(x) (g_rotk_store_pc = (x))
#else
#define ROTK_STORE_PC(x) ((void)0)
#endif
