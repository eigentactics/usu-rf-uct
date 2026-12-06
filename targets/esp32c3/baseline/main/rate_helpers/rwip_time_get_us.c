/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern uint8_t btdm_pwr_state[];
extern uint8_t rwip_env[];

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void (*irq_hook_t)(void);
typedef uint32_t (*time_hook_t)(uint32_t, uint8_t *);

__attribute__((section(C3_BTDM_SECTION(".iram1.6", ".text.rwip_time_get_us"))))
uint32_t rwip_time_get_us(void)
{
    volatile uint32_t *const clock =
        (volatile uint32_t *)(uintptr_t)0x6003101cu;
    volatile uint32_t *const fine =
        (volatile uint32_t *)(uintptr_t)0x60031020u;

    void **osi = *(void **volatile *)&r_osi_funcs_p;
    irq_hook_t enter = (irq_hook_t)((void *volatile *)osi)[5];
    uint32_t power = *(volatile alias_u32 *)(void *)btdm_pwr_state;
    uint32_t coarse;
    uint32_t offset;

    if ((power & ~UINT32_C(4)) == 0) {
        *clock = *clock | UINT32_C(0x80000000);
        while ((*clock & UINT32_C(0x80000000)) != 0) {
        }

        enter();
        coarse = *clock & UINT32_C(0x0fffffff);
        offset = UINT32_C(624) - *fine;

        osi = *(void **volatile *)&r_osi_funcs_p;
        ((irq_hook_t)((void *volatile *)osi)[6])();
    } else {
        enter();
        coarse = *clock & UINT32_C(0x0fffffff);
        uint32_t fine_snapshot = *fine;
        uint32_t counter =
            *(volatile uint32_t *)(uintptr_t)0x60042008u;

        void **modules = *(void **volatile *)&r_modules_funcs_p;
        time_hook_t get_time = (time_hook_t)((void *volatile *)modules)[171];
        uint32_t adjusted = get_time(counter, rwip_env + 12);

        osi = *(void **volatile *)&r_osi_funcs_p;
        ((irq_hook_t)((void *volatile *)osi)[6])();
        offset = adjusted - fine_snapshot + UINT32_C(624);
    }

    /* The retail code also leaves the fine offset in a1. */
    __asm__ volatile ("mv a1, %0" : : "r"(offset) : "a1");
    return coarse;
}
