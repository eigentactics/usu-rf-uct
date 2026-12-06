/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;
extern void **r_modules_funcs_p;

typedef uint32_t rwip_word_t __attribute__((__may_alias__));
typedef uint32_t (*rwip_timer_callback_t)(uint32_t);

uint32_t r_rwip_timer_10ms_handler(void)
{
    volatile rwip_word_t *const control =
        (volatile rwip_word_t *)(uintptr_t)0x6003100cu;
    const volatile uint8_t *const option =
        (const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 0x45u);

    *(volatile rwip_word_t *)(rwip_env + 8) = UINT32_MAX;
    *control = *control & ~UINT32_C(0x200);

    if (*option != 0) {
        *(volatile rwip_word_t *)(uintptr_t)0x6003138cu = UINT32_C(0x200);
    }

    return ((rwip_timer_callback_t)r_modules_funcs_p[66])(4u);
}
