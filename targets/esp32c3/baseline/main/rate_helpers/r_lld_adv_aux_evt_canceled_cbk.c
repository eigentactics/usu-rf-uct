/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_priority[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t adv_u16 __attribute__((__may_alias__));
typedef uint32_t adv_u32 __attribute__((__may_alias__));

typedef uint32_t (*adv_schedule_fn)(void *);
typedef uint32_t (*adv_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*adv_map_fn)(uint32_t);

uint32_t r_lld_adv_aux_evt_canceled_cbk(void *event)
{
    volatile uint8_t *p = event;

    if (p == 0)
        return ((adv_assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 2676);

    uint32_t time = *(volatile adv_u32 *)(p + 4);
    uint32_t previous = *(volatile adv_u32 *)(p + 44);
    uint32_t interval = *(volatile adv_u32 *)(p + 48);

    if (((time - previous) & UINT32_C(0x0fffffff)) >= (interval << 1)) {
        uint8_t priority = p[22];
        uint8_t increment = rwip_priority[17];
        *(volatile adv_u32 *)(p + 44) = time;
        p[22] = (uint8_t)(priority + increment);
    }

    if (((adv_schedule_fn)r_ip_funcs_p[428])(event) == 0)
        return 0;

    uint32_t state = *(volatile adv_u32 *)(p + 36);
    void **platform = r_plf_funcs_p;
    if (state == UINT32_MAX)
        return ((adv_assert_fn)platform[2])(0, "lld_adv.c", 2670);

    uint32_t index = (uint8_t)(9u * p[83]);
    uint32_t flags = p[93];
    const volatile uint8_t *env = p_lld_env;
    uint32_t low = p[70];
    uint32_t limit = *(const volatile adv_u16 *)(env + 212);

    if ((flags & 0xc0u) != 0)
        (void)((adv_assert_fn)platform[2])(0, "lld_adv.c", 688);

    uint32_t first = (low << 8) | ((uint32_t)(limit < 51u) << 6) | flags;
    uint32_t offset = 14u * index;
    uint32_t base = ((adv_map_fn)r_plf_funcs_p[47])(0x1400);
    *(volatile adv_u16 *)(uintptr_t)(base + offset + 8u) = (uint16_t)first;

    uint32_t shifted = (uint32_t)p[92] << 5;
    uint32_t high = *(volatile adv_u16 *)(p + 70) >> 8;

    if ((shifted & ~UINT32_C(0xe0)) != 0)
        (void)((adv_assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 796);
    if ((high & ~UINT32_C(0x1f)) != 0)
        (void)((adv_assert_fn)r_plf_funcs_p[2])(0, "lld_adv.c", 797);

    base = ((adv_map_fn)r_plf_funcs_p[47])(0x1400);
    uint32_t saved = *(volatile adv_u32 *)(p + 16);
    *(volatile adv_u16 *)(uintptr_t)(base + offset + 10u) =
        (uint16_t)(high | shifted);
    p[97] = 0;
    *(volatile adv_u32 *)(p - 36) = saved;
    return base;
}
