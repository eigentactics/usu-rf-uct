/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

/* The relocation addresses the symbol itself, not a pointer stored there. */
extern uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

uint32_t r_rwip_sw_int_handler(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6003100cu;
    volatile uint32_t *const irq_clear =
        (volatile uint32_t *)(uintptr_t)0x6003138cu;

    *control = *control & ~UINT32_C(0x1000);

    if (((const volatile uint8_t *)sdk_cfg_priv_opts_bytes)[69] != 0)
        *irq_clear = UINT32_C(0x1000);

    return ((uint32_t (*)(void))r_ip_funcs_p[431])();
}
