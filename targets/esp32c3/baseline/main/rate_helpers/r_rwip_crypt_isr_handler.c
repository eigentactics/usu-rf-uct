/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void *sdk_cfg_priv_opts;

uint32_t r_rwip_crypt_isr_handler(void)
{
    typedef void (*clear_event_fn)(uint32_t);
    typedef uint8_t *(*get_context_fn)(void);
    typedef uint32_t (*signal_event_fn)(uint32_t);

    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6003100cu;
    volatile uint32_t *const acknowledge =
        (volatile uint32_t *)(uintptr_t)0x6003138cu;
    const volatile uint8_t *const config =
        (const volatile uint8_t *)((uintptr_t)&sdk_cfg_priv_opts + 0x45u);

    ((clear_event_fn)r_modules_funcs_p[688u / 4u])(32u);

    *control = *control & ~UINT32_C(0x80);
    if (*config != 0u)
        *acknowledge = UINT32_C(0x80);

    uint8_t *context = ((get_context_fn)r_plf_funcs_p[240u / 4u])();
    if (((const volatile uint8_t *)context)[32] != 0u)
        return ((signal_event_fn)r_modules_funcs_p[264u / 4u])(2u);

    return (uint32_t)(uintptr_t)context;
}
