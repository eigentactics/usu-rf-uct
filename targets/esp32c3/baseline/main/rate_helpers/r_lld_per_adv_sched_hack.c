/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t u32_alias __attribute__((__may_alias__));
typedef uint16_t u16_alias __attribute__((__may_alias__));

__attribute__((section(".iram1.1")))
uint32_t r_lld_per_adv_sched_hack(uint32_t index)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    const uint32_t offset = index << 2;
    const uintptr_t env = (uintptr_t)*(const volatile u32_alias *)
        ((uintptr_t)lld_per_adv_env + offset);
    volatile u32_alias *const time = (volatile u32_alias *)(env + 4);
    const volatile u32_alias *const interval =
        (const volatile u32_alias *)(env + 64);
    volatile u16_alias *const counter = (volatile u16_alias *)(env + 76);
    volatile uint8_t *const priority = (volatile uint8_t *)(env + 22);
    uint32_t next = *time;
    uint32_t step = *interval;

    *time = (next + step) & mask;
    *counter = (uint16_t)(*counter + 1u);

    const uint32_t now =
        ((uint32_t (*)(uint32_t))r_ip_funcs_p[612 / 4])(offset);

    for (;;) {
        next = *time;
        if (((now - next) & mask) > UINT32_C(0x07fffffe))
            break;

        step = *interval;
        *time = (next + step) & mask;
        *counter = (uint16_t)(*counter + 1u);
    }

    for (unsigned remaining = 15; remaining != 0; --remaining) {
        uint32_t result =
            ((uint32_t (*)(void *, uint32_t))r_ip_funcs_p[1712 / 4])
            ((void *)env, now);

        if (result == 0) {
            *(volatile uint8_t *)(env + 83) = 0;
            return result;
        }

        uint8_t old_priority = *priority;
        uint8_t increment = ((const volatile uint8_t *)rwip_priority)[19];
        *priority = (uint8_t)(old_priority + increment);

        step = *interval;
        next = (*time + step) & mask;
        uint16_t old_counter = *counter;
        *time = next;
        *counter = (uint16_t)(old_counter + 1u);
    }

    return ((uint32_t (*)(uint32_t, uint32_t, const char *, uint32_t))
            r_plf_funcs_p[12 / 4])(next, now, "lld_per_adv.c", 319);
}
