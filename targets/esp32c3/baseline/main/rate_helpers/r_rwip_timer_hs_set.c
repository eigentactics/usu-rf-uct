/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;
extern void **r_plf_funcs_p;

typedef uint32_t (*plf_check_fn)(uint32_t, const char *, uint32_t);

static uint8_t timer_extra_clear_enabled(void)
{
    return *(const volatile uint8_t *)
        ((uintptr_t)&sdk_cfg_priv_opts + 69u);
}

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t r_rwip_timer_hs_set(uint32_t target)
{
    const uint32_t timer_bit = 0x400u;
    uint32_t result = target;

    *(volatile uint32_t *)(void *)rwip_env = target;

    if (target == UINT32_MAX) {
        MMIO32(0x6003100cu) &= ~timer_bit;
        if (timer_extra_clear_enabled() != 0u)
            MMIO32(0x6003138cu) = timer_bit;
    } else {
        if ((target & 0xf0000000u) != 0u) {
            plf_check_fn check = (plf_check_fn)r_plf_funcs_p[2];
            /* The contents of the original .LC0 are not supplied. */
            result = check(0u, "rwip_driver.c", 0xc32u);
        }

        uint8_t extra_clear = timer_extra_clear_enabled();
        MMIO32(0x600310e8u) = target;
        MMIO32(0x60031018u) = timer_bit;
        if (extra_clear != 0u)
            MMIO32(0x6003138cu) = timer_bit;
        MMIO32(0x6003100cu) |= timer_bit;
    }

    return result;
}
