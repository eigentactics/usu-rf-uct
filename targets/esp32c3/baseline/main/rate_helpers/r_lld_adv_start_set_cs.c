/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t sch_slice_params[];
extern uint8_t rwip_coex_cfg[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef int32_t alias_i32 __attribute__((__may_alias__));

typedef void (*timer_set_fn)(uint32_t, uint32_t);
typedef void (*coex_get_fn)(uint32_t, uint32_t, uint8_t *, uint8_t *);
typedef uintptr_t (*cs_base_fn)(uint32_t);
typedef const uint8_t *(*pti_get_fn)(uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static void adv_cs_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_adv.c", line);
}

static void adv_cs_update(volatile uint32_t *reg, uint32_t keep,
                          uint32_t bits)
{
    uint32_t old = *reg;
    *reg = (old & keep) | bits;
}

uint32_t r_lld_adv_start_set_cs(uint32_t index, uint32_t unused,
                              uint32_t clock)
{
    (void)unused;

    uintptr_t env = *(const volatile alias_u32 *)(lld_adv_env + 4u * index);
    uint32_t flags = *(const volatile alias_u16 *)(env + 116u);
    uint8_t coex_out[2] = {0, 0};
    uint32_t cs_type;
    uint32_t pti_type;

    if (flags & 8u) {
        ((timer_set_fn)r_ip_funcs_p[1824 / 4])(
            2u, (clock + 0x1000u) & 0x0fffffffu);
        *(volatile alias_u32 *)(env + 16u) =
            *(const volatile alias_u16 *)(sch_slice_params + 4);
        pti_type = 3u;
        cs_type = 5u;
    } else if (flags & 16u) {
        pti_type = 2u;
        cs_type = 4u;
    } else {
        pti_type = 4u;
        cs_type = 6u;
    }

    ((coex_get_fn)r_modules_funcs_p[480 / 4])(
        cs_type, index, &coex_out[0], &coex_out[1]);

    uint32_t cfg = *(const volatile uint8_t *)(rwip_coex_cfg + 2);
    uint32_t coex7 = coex_out[0];
    uint32_t coex6 = coex_out[1];

    if (coex7 & ~1u)
        adv_cs_assert(66u);
    if (coex6 & ~1u)
        adv_cs_assert(67u);

    uintptr_t base = ((cs_base_fn)r_plf_funcs_p[188 / 4])(1024u);
    *(volatile alias_u16 *)(base + 90u * index) =
        (uint16_t)(cs_type | (coex7 << 7) | (coex6 << 6) |
                   ((cfg & 1u) << 10) | ((cfg & 2u) << 8) |
                   ((cfg & 4u) << 6));

    const volatile uint8_t *pti =
        ((pti_get_fn)r_modules_funcs_p[416 / 4])(pti_type);
    if (!pti)
        return cs_type;

    volatile uint32_t *reg =
        (volatile uint32_t *)(uintptr_t)(0x6003132cu + 4u * index);
    uint32_t v;

    v = pti[1];
    if (index > 11u)
        adv_cs_assert(0x299bu);
    if (v & ~0xfu)
        adv_cs_assert(0x299du);
    adv_cs_update(reg, 0xfffff0ffu, v << 8);

    v = pti[0];
    if (index > 11u)
        adv_cs_assert(0x294au);
    adv_cs_update(reg, 0xbfffffffu, v << 30);

    v = pti[3];
    if (index > 11u)
        adv_cs_assert(0x29bbu);
    if (v & ~0xfu)
        adv_cs_assert(0x29bdu);
    adv_cs_update(reg, 0xfffffff0u, v);

    v = pti[2];
    if (index > 11u)
        adv_cs_assert(0x295au);
    adv_cs_update(reg, 0xdfffffffu, v << 29);

    v = pti[7];
    if (index > 11u)
        adv_cs_assert(0x298bu);
    if (v & ~0xfu)
        adv_cs_assert(0x298du);
    adv_cs_update(reg, 0xffff0fffu, v << 12);

    v = pti[8];
    if (index > 11u)
        adv_cs_assert(0x29abu);
    if (v & ~0xfu)
        adv_cs_assert(0x29adu);
    adv_cs_update(reg, 0xffffff0fu, v << 4);

    v = pti[9];
    if (index > 11u)
        adv_cs_assert(0x297bu);
    if (v & ~0xfu)
        adv_cs_assert(0x297du);
    adv_cs_update(reg, 0xfff0ffffu, v << 16);

    v = *(const volatile alias_u16 *)(pti + 10);
    if (index > 11u)
        adv_cs_assert(0x296au);
    if (v & ~0x1ffu)
        adv_cs_assert(0x296cu);
    adv_cs_update(reg, 0xe00fffffu, v << 20);

    v = pti[6];
    if (index > 11u)
        adv_cs_assert(0x293au);
    adv_cs_update(reg, 0x7fffffffu, v << 31);

    if (*(const volatile alias_i32 *)g_bt_plf_log_level > 2) {
        int dtx = pti[9];
        int prten = pti[6];
        int ifs = pti[1];
        int ifsen = pti[0];
        int rx = pti[3];
        int rxen = pti[2];
        int drx = pti[8];
        int difs = pti[7];
        int time = *(const volatile alias_u16 *)(pti + 10);

        ets_printf("PTI CNTL CS[%d] REG[%08x] TYPE[EXT ADV] RXEN[%d] RX[%d], IFSEN[%d] IFS[%d] PRTEN[%d] TIME[%d] DIFS[%d] DRX[%d] DTX[%d]\n", (int)index, (uint32_t)(uintptr_t)reg,
                   rxen, rx, ifsen, ifs, prten, time, difs, drx, dtx);
    }

    return cs_type;
}
