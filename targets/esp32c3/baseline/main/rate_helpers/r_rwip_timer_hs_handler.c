/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t rwip_env[];
extern void **r_ip_funcs_p;

/* The relocation addresses this symbol's storage, not its pointer value. */
extern const volatile uint8_t sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*timer_callback_t)(void);

uint32_t r_rwip_timer_hs_handler(void)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6003100cu;

    *(volatile alias_u32 *)rwip_env = UINT32_MAX;

    uint32_t value = *control;
    *control = value & ~UINT32_C(0x400);

    if (sdk_cfg_priv_opts_bytes[0x45] != 0) {
        *(volatile uint32_t *)(uintptr_t)0x6003138cu = UINT32_C(0x400);
    }

    return ((timer_callback_t)r_ip_funcs_p[0x710u / 4u])();
}
