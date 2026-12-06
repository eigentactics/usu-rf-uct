/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t s_mesh_roots_ie_life[32];
extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t s_mesh_conflict_roots;

extern void _wifi_vnd_ext_mesh_roots_free(uint32_t);
extern uint32_t mesh_get_vnd_roots_len(void);
extern const char *roots_type2str(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t mesh_word __attribute__((__may_alias__));

static uint32_t load_word(const void *p)
{
    return *(const volatile mesh_word *)p;
}

static void store_word(void *p, uint32_t value)
{
    *(volatile mesh_word *)p = value;
}

uint32_t _mesh_check_window_open_expire(uint32_t type, uint32_t len_addr)
{
    if (len_addr == 0)
        return 258;

    uint8_t *entry = s_mesh_roots_ie_life + ((uint32_t)(uint8_t)(type - 2u) << 4);
    mesh_clock_fn clock_fn = (mesh_clock_fn)g_osi_funcs_p[66];
    uint32_t saved_hi = load_word(entry + 12);
    uint32_t saved_lo = load_word(entry + 8);

    if ((saved_hi | saved_lo) == 0) {
        uint64_t now = clock_fn();
        store_word(entry + 8, (uint32_t)now);
        store_word(entry + 12, (uint32_t)(now >> 32));
        return 0;
    }

    uint64_t first = clock_fn();
    uint32_t first_hi = (uint32_t)(first >> 32);
    saved_hi = load_word(entry + 12);
    int earlier = (first_hi ^ UINT32_C(0x80000000)) <
                  (saved_hi ^ UINT32_C(0x80000000));
    if (first_hi == saved_hi)
        earlier = (uint32_t)first < load_word(entry + 8);

    clock_fn = (mesh_clock_fn)g_osi_funcs_p[66];
    uint64_t now = clock_fn();
    saved_lo = load_word(entry + 8);
    saved_hi = load_word(entry + 12);

    uint32_t now_lo = (uint32_t)now;
    uint32_t now_hi = (uint32_t)(now >> 32);
    uint32_t delta_lo = now_lo - saved_lo;
    uint32_t delta_hi;

    if (earlier) {
        /* The earlier-time path complements only the saved low word. */
        delta_hi = now_hi + saved_hi + (uint32_t)(now_lo >= saved_lo);
    } else {
        delta_hi = now_hi - saved_hi - (uint32_t)(now_lo < saved_lo);
    }

    uint32_t elapsed = (delta_hi << 22) | (delta_lo >> 10);
    if (elapsed <= UINT32_C(0x3a97))
        return 0;

    _wifi_vnd_ext_mesh_roots_free(type);
    *(volatile uint8_t *)entry = 1;
    store_word(entry + 8, 0);
    store_word(entry + 12, 0);

    void *len_out = (void *)(uintptr_t)len_addr;
    uint32_t len = mesh_get_vnd_roots_len();
    store_word(len_out, len);

    const char *name = roots_type2str(type);
    uint32_t conflict_addr = s_mesh_conflict_roots;
    const volatile uint8_t *life = s_mesh_roots_ie_life;
    int fixed_expired = life[0];
    int gone_expired = life[16];
    int conflict_count = conflict_addr
        ? *(const volatile uint8_t *)(uintptr_t)conflict_addr
        : 0;

    wifi_log(1, 0x200000, 2,
             "%d<%s-window>open time expires, duration:%d seconds, "
             "expire<fixed:%d, gone:%d>, my_ie_len:%d, conflict_roots->num:%d",
             2188, name, (int)(elapsed >> 10), fixed_expired, gone_expired,
             (int)len, conflict_count);

    if (load_word(len_out) != 0) {
        const volatile uint8_t *roots = wifi_vnd_ext_mesh_roots;
        int gone_count = roots[25];
        int fixed_used = (int)(load_word(wifi_vnd_ext_mesh_roots + 16) & 1u);
        int yield_used = (int)(load_word(wifi_vnd_ext_mesh_roots + 8) & 1u);
        int announce_used = (int)(load_word(wifi_vnd_ext_mesh_roots) & 1u);
        int fixed_count = roots[17];
        int yield_count = roots[9];
        int announce_count = roots[1];
        int gone_used = (int)(load_word(wifi_vnd_ext_mesh_roots + 24) & 1u);

        wifi_log(1, 0x200000, 2,
                 "%d[used:%d,%d,%d,%d], count<announce:%d, yield:%d, fixed:%d, gone:%d>",
                 2195, announce_used, yield_used, fixed_used, gone_used,
                 announce_count, yield_count, fixed_count, gone_count);
    }

    return 0;
}
