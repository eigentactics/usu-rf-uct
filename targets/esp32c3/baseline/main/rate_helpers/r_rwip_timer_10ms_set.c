/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;

typedef uint32_t (*osi_callback_t)(uint32_t);
typedef uint32_t (*plf_callback_t)(uint32_t, const char *, uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t r_rwip_timer_10ms_set(uint32_t timer)
{
    const uint32_t mask = UINT32_C(0x200);
    volatile uint32_t *const saved_timer =
        (volatile uint32_t *)(void *)(rwip_env + 8);
    /* The configuration byte is relative to the symbol, not its value. */
    const volatile uint8_t *const extra_ack =
        (const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 69u);

    uint32_t a0 = ((osi_callback_t)r_osi_funcs_p[5])(timer);

    if (timer == UINT32_MAX) {
        *saved_timer = timer;
        REG32(0x6003100c) &= ~mask;
        if (*extra_ack != 0)
            REG32(0x6003138c) = mask;
    } else {
        *saved_timer = timer << 5;
        if ((timer & UINT32_C(0xff800000)) != 0) {
            /* The contents of .LC0 were not supplied. */
            a0 = ((plf_callback_t)r_plf_funcs_p[2])(0u, "rwip_driver.c", 3079u);
        }

        uint8_t ack = *extra_ack;
        REG32(0x600310e4) = timer;
        REG32(0x60031018) = mask;
        if (ack != 0)
            REG32(0x6003138c) = mask;
        REG32(0x6003100c) |= mask;
    }

    /* The tail call receives the value left in a0 by the last callback. */
    return ((osi_callback_t)r_osi_funcs_p[6])(a0);
}
