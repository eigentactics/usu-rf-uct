/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void *sdk_cfg_priv_opts;
extern void **r_ip_funcs_p;

typedef uint32_t rwip_word_t __attribute__((__may_alias__));
typedef uint32_t (*rwip_timer_callback_t)(void);

uint32_t r_rwip_timer_hus_handler(void)
{
    volatile rwip_word_t *const control =
        (volatile rwip_word_t *)(uintptr_t)0x6003100cu;

    *(volatile rwip_word_t *)(rwip_env + 4) = UINT32_MAX;
    *control = *control & ~UINT32_C(0x800);

    /* The offset is relative to the symbol itself, not its pointer value. */
    if (*(const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 0x45u)) {
        *(volatile rwip_word_t *)(uintptr_t)0x6003138cu = UINT32_C(0x800);
    }

    return ((rwip_timer_callback_t)r_ip_funcs_p[426])();
}
