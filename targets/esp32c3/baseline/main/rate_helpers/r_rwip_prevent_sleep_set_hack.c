/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint8_t rwip_env[];

typedef uint32_t (*osi_abi_fn)(uint32_t);
typedef uint16_t __attribute__((__may_alias__)) rwip_halfword_t;

uint32_t r_rwip_prevent_sleep_set_hack(uint32_t mask)
{
    uint32_t irq_state = ((osi_abi_fn)r_osi_funcs_p[5])(mask);

    volatile rwip_halfword_t *prevent_sleep =
        (volatile rwip_halfword_t *)(rwip_env + 22);
    *prevent_sleep = (uint16_t)(*prevent_sleep | mask);

    if (mask == UINT32_C(0x200)) {
        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x600110e0);
        *reg = *reg | UINT32_C(0x20000000);
    }

    return ((osi_abi_fn)r_osi_funcs_p[6])(irq_state);
}
