/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;
extern uint8_t rwip_param[];
extern void *sdk_cfg_priv_opts;
extern void *p_lld_env;
extern uint8_t lld_exp_sync_pos_tab[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef int32_t i32_alias __attribute__((__may_alias__));

typedef uintptr_t (*em_addr_fn)(uint32_t);
typedef void (*assert_err_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*assert_param_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint8_t (*param_get_fn)(uint8_t, uint8_t *, uint8_t *);
typedef param_get_fn param_get_alias __attribute__((__may_alias__));

#define REG32(off) (*(volatile uint32_t *)(uintptr_t)(0x60031000u + (off)))
#define EM16(addr) (*(volatile u16_alias *)(uintptr_t)(addr))

static inline uintptr_t em_addr(uint32_t offset)
{
    return ((em_addr_fn)r_plf_funcs_p[188 / 4])(offset);
}

static inline void report_assert(uint32_t line)
{
    ((assert_err_fn)r_plf_funcs_p[8 / 4])(0, "lld.c", line);
}

uint32_t r_lld_core_init(uint32_t mode)
{
    if (mode == 2) {
        for (uint32_t off = 0; off < 96; off += 8)
            EM16(em_addr(0xc00u) + off) = 0;

        ((void (*)(void))r_ip_funcs_p[632 / 4])();
        REG32(0xd0) &= ~0x1000u;
        REG32(0x50) = 0;
    } else if (mode != 1) {
        return mode;
    }

    uint8_t length = 4;
    _Alignas(uint32_t) uint8_t param[4];
    param_get_fn get_param = *(param_get_alias *)(void *)rwip_param;

    if (get_param(49, &length, param) == 0) {
        uint32_t value = *(const u32_alias *)(const void *)param;

        if (value & 0x80000000u)
            report_assert(0xa7d);
        if (value & 0x00800000u)
            report_assert(0xa7f);
        if (value & 0x00008000u)
            report_assert(0xa81);
        if (value & 0x00000080u)
            report_assert(0xa83);

        REG32(0x50) = value | 0x80808080u;
    }

    /* The configuration bytes are at the symbol itself, not at a loaded pointer. */
    const volatile uint8_t *const cfg =
        (const volatile uint8_t *)(uintptr_t)&sdk_cfg_priv_opts;

    uint32_t timing = cfg[26];
    uint32_t low = *(const volatile u16_alias *)(cfg + 46);
    uint32_t high = *(const volatile u16_alias *)(cfg + 48);

    REG32(0x00) = 0x00100600u | ((timing + 1u) >> 1);
    low = (uint16_t)(low << 1);
    high <<= 17;

    if (high & 0xfc000000u)
        report_assert(0x1902);
    if (low & 0xfe00u)
        report_assert(0x1903);

    REG32(0xe0) = high | low;

    uint32_t control = 0x00040166u;
    if (cfg[69] != 0) {
        REG32(0x2d8) |= 0x80000000u;
        REG32(0x2d8) |= 30u;
        control = 0x00640166u;
    }

    REG32(0x0c) = control;
    REG32(0x120) = 0xffff02d9u;
    REG32(0x130) = 0x000c0c00u;
    REG32(0x134) = 0x00000c00u;
    REG32(0x138) = 0x000c0c00u;
    REG32(0x13c) = 0x00000c00u;
    REG32(0x170) = 0x000a0c60u;
    REG32(0x174) = 0x00000c60u;
    REG32(0x148) = 16;

    for (int32_t i = 0; i < 10; ++i) {
        uint32_t off = (uint32_t)i * 20u;
        uint16_t next = (uint16_t)(0x1000u + 20u * ((i + 1) % 10));

        EM16(em_addr(0x1000u) + off) = next;
        int32_t count = ((int32_t (*)(void))r_ip_funcs_p[232 / 4])();

        if (i < count) {
            uint32_t buf = ((uint32_t (*)(void))r_ip_funcs_p[252 / 4])();
            if (buf == 0)
                report_assert(264);

            uintptr_t addr = em_addr(0x1000u);
            uint8_t *env = (uint8_t *)p_lld_env;
            EM16(addr + off + 18u) = (uint16_t)buf;
            env[217] = (uint8_t)i;
        } else {
            EM16(em_addr(0x1000u) + off + 18u) = 0;
            uint16_t link = EM16(em_addr(0x1000u) + off);
            EM16(em_addr(0x1000u) + off) =
                (uint16_t)((link & 0x7fffu) | 0x8000u);
        }

        uint16_t flags = EM16(em_addr(0x1000u) + off + 2u);
        EM16(em_addr(0x1000u) + off + 2u) =
            (uint16_t)((flags & 0x7fffu) | 0x8000u);
    }

    uint32_t limit = cfg[6] != 0 ? 258u : 255u;
    REG32(0x2d4) = (REG32(0x2d4) & ~0x1ffu) | limit;

    if (*(const i32_alias *)(const void *)g_bt_plf_log_level > 2)
        ets_printf("RX MAX LENGTH %d\n", (int)limit); /* a1 = limit (+0x314) */

    REG32(0x24) = 0x1000u;

    for (uint32_t i = 0; i < 12; ++i) {
        uint32_t off = 2u + 90u * i;
        uint16_t entry = EM16(em_addr(0x400u) + off);
        EM16(em_addr(0x400u) + off) = (uint16_t)((entry & 0xffe0u) | i);
    }

    volatile u16_alias *sync =
        (volatile u16_alias *)(void *)lld_exp_sync_pos_tab;
    sync[0] = (uint16_t)(((REG32(0x90) >> 8) & 0x7fu) + 40u);
    sync[1] = (uint16_t)(((REG32(0x94) >> 8) & 0x7fu) + 24u);
    sync[2] = (uint16_t)(((REG32(0x98) >> 8) & 0xffu) + 336u);
    sync[3] = (uint16_t)(((REG32(0x98) >> 8) & 0xffu) + 336u);

    uint32_t result = ((uint32_t (*)(void))r_osi_funcs_p[136 / 4])();
    REG32(0x178) = (result & 0x003fffffu) | 0x80000000u;
    result = ((uint32_t (*)(void))r_osi_funcs_p[136 / 4])();
    result = (result & 0x003fffffu) | 0x80000000u;
    REG32(0x17c) = result;

    REG32(0x00) |= 0x100u;
    if (REG32(0x04) != 0x09001b00u) {
        void *entry = r_plf_funcs_p[12 / 4];
        uint32_t observed = REG32(0x04);
        return ((assert_param_fn)entry)(observed, 0x09001b00u, "lld.c", 324);
    }

    return result;
}
