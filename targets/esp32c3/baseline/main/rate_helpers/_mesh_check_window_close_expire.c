/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_roots_ie_life[32];
extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef int64_t (*mesh_clock_fn)(void);

static inline uint32_t mesh_load_word(const uint8_t *p)
{
    return *(const volatile mesh_word *)p;
}

static inline void mesh_store_word(uint8_t *p, uint32_t value)
{
    *(volatile mesh_word *)p = value;
}

static inline mesh_clock_fn mesh_clock(void)
{
    return (mesh_clock_fn)g_osi_funcs_p[264u / sizeof(void *)];
}

uint32_t _mesh_check_window_close_expire(uint32_t window);

/*
 * The retail implementation also consumes the incoming a1 register on
 * expiration. Bind a two-register C entry to the original ELF symbol so
 * that this value is preserved despite the nominal one-argument prototype.
 */
uint32_t mesh_check_window_close_expire_entry(uint32_t window, int ie_len)
    __asm__("_mesh_check_window_close_expire");

uint32_t mesh_check_window_close_expire_entry(uint32_t window, int ie_len)
{
    if (window > 1u)
        return UINT32_MAX;

    uint8_t *entry = s_mesh_roots_ie_life + 16u * window;
    if (*(volatile uint8_t *)entry == 0)
        return 0;

    mesh_clock_fn clock = mesh_clock();
    uint32_t start_hi = mesh_load_word(entry + 12);
    uint32_t start_lo = mesh_load_word(entry + 8);

    if ((start_hi | start_lo) == 0) {
        uint64_t now = (uint64_t)clock();
        mesh_store_word(entry + 8, (uint32_t)now);
        mesh_store_word(entry + 12, (uint32_t)(now >> 32));
        return 0;
    }

    uint64_t first = (uint64_t)clock();
    uint32_t first_hi = (uint32_t)(first >> 32);
    start_hi = mesh_load_word(entry + 12);

    /* Compare the high words as signed, and the low words as unsigned. */
    int earlier =
        (first_hi ^ UINT32_C(0x80000000)) <
        (start_hi ^ UINT32_C(0x80000000));
    if (first_hi == start_hi)
        earlier = (uint32_t)first < mesh_load_word(entry + 8);

    uint64_t now = (uint64_t)mesh_clock()();
    start_lo = mesh_load_word(entry + 8);
    start_hi = mesh_load_word(entry + 12);

    uint64_t delta;
    if (earlier) {
        /* Retail adds the saved high word and the negated low word. */
        delta = now + ((uint64_t)start_hi << 32)
                    + (uint64_t)(uint32_t)~start_lo + UINT64_C(1);
    } else {
        delta = now - (((uint64_t)start_hi << 32) | start_lo);
    }

    uint32_t elapsed = (uint32_t)(delta >> 10);
    if (elapsed <= UINT32_C(0x1d4bf))
        return 0;

    *(volatile uint8_t *)entry = 0;
    mesh_store_word(entry + 8, 0);
    mesh_store_word(entry + 12, 0);

    uint32_t conflict_addr = s_mesh_conflict_roots;
    int fixed = s_mesh_roots_ie_life[0];
    int gone = s_mesh_roots_ie_life[16];
    int conflicts = conflict_addr
        ? *(const uint8_t *)(uintptr_t)conflict_addr : 0;

    wifi_log(1u, 0x200000u, 2u,
             "%d<%s-window>close time expires, duration:%d seconds, "
             "expire<fixed:%d, gone:%d>, my_ie_len:%d, "
             "conflict_roots->num:%d",
             1996, window == 0 ? "fixed" : "gone",
             (int)(elapsed >> 10), fixed, gone, ie_len, conflicts);

    if (ie_len != 0) {
        const uint8_t *roots = wifi_vnd_ext_mesh_roots;
        int used0 = (int)(mesh_load_word(roots) & 1u);
        int used1 = (int)(mesh_load_word(roots + 8) & 1u);
        int used2 = (int)(mesh_load_word(roots + 16) & 1u);
        int used3 = (int)(mesh_load_word(roots + 24) & 1u);

        wifi_log(1u, 0x200000u, 2u,
                 "%d[used:%d,%d,%d,%d], "
                 "count<announce:%d, yield:%d, fixed:%d, gone:%d>",
                 2007, used0, used1, used2, used3,
                 (int)roots[1], (int)roots[9],
                 (int)roots[17], (int)roots[25]);
    }

    return 0;
}
