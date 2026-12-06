/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing identifies three local literals but does not include their
 * bytes. Export the original .LC0, .LC1, and .LC2 under the names below
 * when linking. This preserves the assertion and logging arguments
 * without guessing their contents.
 */
extern const char r_lld_con_start_lc0[] __asm__("w59_lld_con_LC0");
extern const char r_lld_con_start_lc1[] __asm__("w59_lld_con_LC1");
extern const char r_lld_con_start_lc2[] __asm__("w59_lld_con_LC2");

extern unsigned char *volatile lld_con_env[];
extern const volatile unsigned char rwip_priority[];
extern const volatile unsigned char rwip_coex_cfg[];
extern const volatile unsigned char sdk_cfg_priv_opts[];
extern const volatile unsigned char *volatile p_lld_env;
extern const volatile uint16_t co_sca2ppm[];
extern const volatile uint16_t connect_req_dur_tab[];
extern volatile int32_t g_bt_plf_log_level;

extern void *r_ke_malloc(uint32_t, uint32_t);
extern uint32_t r_lld_read_clock(void);
extern void r_lld_con_evt_canceled_cbk_eco(void);
extern void r_lld_con_evt_start_cbk_eco(void);
extern void r_lld_con_max_lat_calc(uint32_t);
extern void r_bt_rma_get_ant_by_act(uint32_t, uint32_t,
                                    uint8_t *, uint8_t *);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_lld_con_set_tx_power(uint32_t, uint32_t);
extern void r_lld_con_evt_time_update_eco(uint32_t);
extern const volatile unsigned char *r_bt_rf_coex_st_param_get(uint32_t);
extern void r_lld_con_sched_hack(uint32_t, uint32_t, uint32_t);
extern void r_sch_slice_per_add(uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern int ets_printf(const char *, ...);

/* Use a distinct C identifier so the explicit memset remains a call. */
extern void *con_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t con_u16 __attribute__((__may_alias__));
typedef uint32_t con_u32 __attribute__((__may_alias__));

static inline uint32_t load8(const volatile unsigned char *p, size_t off)
{
    return p[off];
}

static inline uint32_t load16(const volatile unsigned char *p, size_t off)
{
    return *(const volatile con_u16 *)(p + off);
}

static inline uint32_t load32(const volatile unsigned char *p, size_t off)
{
    return *(const volatile con_u32 *)(p + off);
}

static inline void store8(volatile unsigned char *p, size_t off, uint32_t v)
{
    p[off] = (unsigned char)v;
}

static inline void store16(volatile unsigned char *p, size_t off, uint32_t v)
{
    *(volatile con_u16 *)(p + off) = (uint16_t)v;
}

static inline void store32(volatile unsigned char *p, size_t off, uint32_t v)
{
    *(volatile con_u32 *)(p + off) = v;
}

static inline void check(int ok, uint32_t line)
{
    if (!ok)
        r_assert_err(0, r_lld_con_start_lc0, line);
}

static inline int is_phy_2_or_3(uint32_t phy)
{
    return (uint8_t)(phy - 2u) <= 1u;
}

/* Each access performs its own EMI address lookup, including both
 * accesses in an EMI read-modify-write. */
static inline uint32_t emi_read16(uint32_t base, uint32_t off)
{
    uintptr_t addr = r_emi_get_mem_addr_by_offset(base);
    return load16((const volatile unsigned char *)(addr + off), 0);
}

static inline void emi_write16(uint32_t base, uint32_t off, uint32_t v)
{
    uintptr_t addr = r_emi_get_mem_addr_by_offset(base);
    store16((volatile unsigned char *)(addr + off), 0, v);
}

static inline void coex_update(volatile con_u32 *reg, uint32_t id,
                               uint32_t value, unsigned shift, uint32_t keep,
                               uint32_t id_line, uint32_t value_line)
{
    check(id <= 11u, id_line);
    value <<= shift;
    if (value_line != 0)
        check((value & keep) == 0, value_line);
    *reg = (*reg & keep) | value;
}

uint8_t r_lld_con_start(uint8_t link_id, const void *params)
{
    const uint32_t id = link_id;
    const volatile unsigned char *p = params;
    unsigned char *env;

    if (lld_con_env[id] != NULL)
        return 12;

    env = r_ke_malloc(156, 0);
    lld_con_env[id] = env;
    if (env == NULL) {
        r_ble_log_internal_x1(0x80030114u, id);
        r_assert_err(0, r_lld_con_start_lc0, 0xf96);
        return 12;
    }

    uint32_t clock = r_lld_read_clock();
    uint8_t ant0 = 0;
    uint8_t ant1 = 0;
    con_memset(env, 0, 156);

    store32(env, 32, (uintptr_t)&r_lld_con_evt_canceled_cbk_eco);
    store32(env, 24, (uintptr_t)&r_lld_con_evt_start_cbk_eco);
    uint32_t priority = load8(rwip_priority, 10);
    store8(env, 142, id);
    store8(env, 22, priority);
    store16(env, 20, 0x2000);

    uint32_t role = load8(p, 36);
    if (role > 1)
        r_assert_param(1, role, r_lld_con_start_lc0, 0xec0);

    uint32_t flags = load16(env, 132) & ~1u;
    flags |= load8(p, 36);
    store16(env, 112, load8(p, 7) << 2);
    store32(env, 96, load16(p, 8) << 2);
    store32(env, 100, load16(p, 10) << 2);
    store16(env, 114, load16(p, 12));
    store32(env, 104, load16(p, 14) << 5);
    store8(env, 141, load8(p, 21));
    uint32_t ppm = co_sca2ppm[load8(p, 22)];
    store16(env, 144, 0);
    store8(env, 146, 0);
    store16(env, 122, ppm);
    store16(env, 132, (flags & ~0x400u) | 0x10u);
    store16(env, 134, 27);
    store32(env, 36, 0);
    store32(env, 48, 0);
    store32(env, 124, 0);
    store32(env, 128, 0);

    uint32_t phy = load8(p, 37);
    uint32_t duration = is_phy_2_or_3(phy) ? 2704u : 328u;
    store16(env, 136, duration);
    store16(env, 138, duration);
    store8(env, 140, 27);
    store8(env, 147, phy);
    store8(env, 148, phy);
    store8(env, 149, 0);
    if (flags & 1u)
        r_lld_con_max_lat_calc(load8(env, 142));

    uint32_t activity = 2u + (load8(p, 36) != 0);
    r_bt_rma_get_ant_by_act(activity, id, &ant0, &ant1);

    uint32_t coex_cfg = load8(rwip_coex_cfg, 0);
    uint32_t ant_bits0 = (uint32_t)ant0 << 7;
    uint32_t ant_bits1 = (uint32_t)ant1 << 6;
    check((ant_bits0 & ~0x80u) == 0, 66);
    check((ant_bits1 & ~0x40u) == 0, 67);

    const uint32_t cs = 90u * id;
    emi_write16(0x400, cs, activity | ant_bits0 | ant_bits1 |
                ((coex_cfg & 1u) << 10) | ((coex_cfg & 2u) << 8) |
                ((coex_cfg & 4u) << 6));

    phy = load8(p, 37);
    uint32_t other_phy = phy;
    if (load8(sdk_cfg_priv_opts, 67) && is_phy_2_or_3(phy))
        other_phy = (uint8_t)(load8(p_lld_env, 218) + 2u);
    check(((phy << 2) & ~0xcu) == 0, 399);
    check((other_phy & ~3u) == 0, 400);
    emi_write16(0x400, cs + 4, 0x1100u | (phy << 2) | other_phy);
    check((id & ~31u) == 0, 230);
    emi_write16(0x400, cs + 2, 0x800u | id);

    emi_write16(0x400, cs + 12, load16(p, 0));
    emi_write16(0x400, cs + 14, load16(p, 2));
    emi_write16(0x400, cs + 16, load16(p, 4));
    emi_write16(0x400, cs + 18, load8(p, 6));

    uint32_t hop = load8(env, 141);
    uint32_t mode = load8(p, 38);
    emi_write16(0x400, cs + 22,
                0x8000u | ((hop & 31u) << 8) | (mode << 14));
    mode = load8(p, 38);
    flags = load16(env, 132);
    store16(env, 132, (flags & ~0x200u) | ((mode ^ 1u) << 9));

    emi_write16(0x400, cs + 24, 0);
    r_lld_con_set_tx_power(id, activity);
    r_lld_con_evt_time_update_eco(id);

    emi_write16(0x400, cs + 40, 251);
    emi_write16(0x400, cs + 42, 0);
    emi_write16(0x400, cs + 26, load8(sdk_cfg_priv_opts, 26));
    for (uint32_t i = 0; i < 6; i += 2) {
        uint32_t hi = load8(p, 17 + i);
        uint32_t lo = load8(p, 16 + i);
        emi_write16(0x400, cs + 34 + i, (hi << 8) | lo);
    }

    const volatile unsigned char *coex =
        r_bt_rf_coex_st_param_get(load8(p, 36) != 0);
    if (coex != NULL) {
        uintptr_t reg_addr = 0x6003132cu + 4u * id;
        volatile con_u32 *reg = (volatile con_u32 *)reg_addr;

        coex_update(reg, id, load8(coex, 1), 8, 0xfffff0ffu, 0x299b, 0x299d);
        coex_update(reg, id, load8(coex, 0), 30, 0x3fffffffu, 0x294a, 0);
        coex_update(reg, id, load8(coex, 3), 0, 0xfffffff0u, 0x29bb, 0x29bd);
        coex_update(reg, id, load8(coex, 2), 29, 0xdfffffffu, 0x295a, 0);
        coex_update(reg, id, load8(coex, 7), 12, 0xffff0fffu, 0x298b, 0x298d);
        coex_update(reg, id, load8(coex, 8), 4, 0xffffff0fu, 0x29ab, 0x29ad);
        coex_update(reg, id, load8(coex, 9), 16, 0xfff0ffffu, 0x297b, 0x297d);
        coex_update(reg, id, load16(coex, 10), 20, 0xe00fffffu, 0x296a, 0x296c);
        coex_update(reg, id, load8(coex, 6), 31, 0x7fffffffu, 0x293a, 0);

        if (g_bt_plf_log_level > 2) {
            int c9 = (int)load8(coex, 9);
            int c1 = (int)load8(coex, 1);
            int c0 = (int)load8(coex, 0);
            int c3 = (int)load8(coex, 3);
            int c2 = (int)load8(coex, 2);
            int c8 = (int)load8(coex, 8);
            int c7 = (int)load8(coex, 7);
            int c10 = (int)load16(coex, 10);
            int c6 = (int)load8(coex, 6);
            int log_role = (int)load8(p, 36);
            ets_printf(r_lld_con_start_lc2, id, (void *)reg_addr, log_role,
                       c2, c3, c0, c1, c6, c10, c7, c8, c9);
        }
    }

    for (uint32_t i = 0; i < 2; ++i) {
        uint32_t first = (uint8_t)(9u * load8(env, 142));
        uint32_t desc = 14u * (uint8_t)(first + i);
        uint32_t next = 14u * (uint8_t)(first + ((i + 1u) & 1u));
        emi_write16(0x1400, desc, 0x8000u | (0x1400u + next));
        emi_write16(0x1400, desc + 2, 0);
        emi_write16(0x1400, desc + 4, 0);

        coex = r_bt_rf_coex_st_param_get(load8(p, 36) != 0);
        if (coex != NULL) {
            if (g_bt_plf_log_level > 2) {
                int c5 = (int)load8(coex, 5);
                int c4 = (int)load8(coex, 4);
                ets_printf(r_lld_con_start_lc1, c4, c5);
            }

            uint32_t bits = load8(coex, 5) << 8;
            check((bits & 0xfffff0ffu) == 0, 831);
            uint32_t word = emi_read16(0x1400, desc + 10);
            emi_write16(0x1400, desc + 10, (word & 0xf0ffu) | bits);

            bits = load8(coex, 4) << 12;
            word = emi_read16(0x1400, desc + 10);
            emi_write16(0x1400, desc + 10, (word & 0xefffu) | bits);
        }
    }

    emi_write16(0x400, cs + 28, 0x1400u + 126u * load8(env, 142));

    uint32_t is_role_one = load16(env, 132) & 1u;
    uint32_t fine = 0;
    uint32_t start;
    if (is_role_one) {
        phy = load8(p, 37);
        uint32_t req_duration = connect_req_dur_tab[phy];
        uint32_t input_fine = load16(p, 24);
        uint32_t anchor = load32(p, 28);
        fine = (uint16_t)(2u * req_duration + input_fine);
        uint32_t adjusted_anchor = anchor;
        while (fine > 624u) {
            fine -= 625u;
            adjusted_anchor = (adjusted_anchor + 1u) & 0x0fffffffu;
        }

        uint32_t extra = load8(p, 39) == 0 ? 4u : (phy <= 1u ? 8u : 12u);
        store32(env, 80, anchor);
        store16(env, 110, fine);
        uint32_t half_window = load16(env, 112) >> 1;
        uint32_t offset = load32(env, 96);
        start = (half_window + offset + adjusted_anchor + extra) & 0x0fffffffu;
    } else {
        start = load32(p, 32);
        store16(env, 110, 0);
        store32(env, 80, start);
    }

    uint32_t anchor = load32(env, 80);
    store32(env, 72, start);
    store32(env, 84, anchor);
    store32(env, 88, anchor);
    store16(env, 108, fine);
    if (is_role_one)
        store32(env, 76, 625u * load16(env, 112));
    else
        store32(env, 76, load8(sdk_cfg_priv_opts, 26) << 1);
    store32(env, 8, fine);

    r_lld_con_sched_hack(id, clock, 0);
    uint32_t min_duration = load16(env, 16);
    uint32_t interval = load32(env, 100);
    uint32_t slice_id = load8(env, 142);
    r_sch_slice_per_add(4, slice_id, interval, min_duration, 0);
    return 0;
}
