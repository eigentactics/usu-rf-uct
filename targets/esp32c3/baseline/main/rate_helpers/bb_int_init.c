/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void *sdk_cfg_priv_opts;
extern uint32_t bb_hw_intr_set(uint32_t);

typedef uint32_t (*bb_word_fn)(uint32_t);

static inline uint32_t bb_call_platform(uint32_t arg)
{
    return ((bb_word_fn)(uintptr_t)r_plf_funcs_p[60])(arg);
}

uint32_t bb_int_init(uint32_t arg)
{
    uint32_t a0 = bb_call_platform(arg);

    if (((const uint8_t *)(uintptr_t)a0)[17] != 0) {
        a0 = bb_call_platform(a0);
        if ((((const uint8_t *)(uintptr_t)a0)[17] & 4u) != 0) {
            volatile uint32_t *reg =
                (volatile uint32_t *)(uintptr_t)0x600118fcu;
            *reg = *reg | 0x08000000u;
        } else {
            a0 = bb_hw_intr_set(0x10400u);
        }
    }

    a0 = bb_call_platform(a0);
    if (((const uint8_t *)(uintptr_t)a0)[25] == 1 ||
        *(const uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 12u) != 0) {
        return ((bb_word_fn)(uintptr_t)r_ip_funcs_p[72])(arg);
    }

    return a0;
}
