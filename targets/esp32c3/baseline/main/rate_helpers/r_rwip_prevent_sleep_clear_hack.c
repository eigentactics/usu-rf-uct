/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern void **r_osi_funcs_p;
extern uint8_t rwip_env[];

typedef uint32_t (*osi_callback_t)(uint32_t);
typedef uint16_t __attribute__((__may_alias__)) env_halfword_t;

__attribute__((__section__(C3_BTDM_SECTION(".iram1.5", ".text.r_rwip_prevent_sleep_clear_hack"))))
uint32_t r_rwip_prevent_sleep_clear_hack(uint32_t mask)
{
    uint32_t saved = ((osi_callback_t)r_osi_funcs_p[5])(mask);

    volatile env_halfword_t *flags =
        (volatile env_halfword_t *)(void *)(rwip_env + 22);
    *flags = (uint16_t)((uint32_t)*flags & ~mask);

    if (mask == UINT32_C(512)) {
        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x600110e0);
        *reg = *reg & UINT32_C(0xdfffffff);
    }

    return ((osi_callback_t)r_osi_funcs_p[6])(saved);
}
