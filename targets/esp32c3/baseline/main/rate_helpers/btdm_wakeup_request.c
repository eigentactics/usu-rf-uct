/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern uint32_t btdm_get_power_state_impl(void);

uint32_t btdm_wakeup_request(void)
{
    typedef void (*enter_fn)(void);
    typedef uint32_t (*convert_fn)(uint32_t, uint32_t *);
    typedef uint32_t (*exit_fn)(void);

    void **volatile *const osi = &r_osi_funcs_p;
    void *volatile *table = *osi;

    ((enter_fn)table[5])();

    const uint32_t state = btdm_get_power_state_impl();
    if ((uint8_t)(state - UINT32_C(1)) <= 1u) {
        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)0x60042000u;
        const uint32_t status = *control;
        table = *osi;

        if ((status & UINT32_C(0x8000)) != 0u) {
            const uint32_t first =
                *(volatile uint32_t *)(uintptr_t)0x60042004u;
            const uint32_t second =
                *(volatile uint32_t *)(uintptr_t)0x60042008u;
            const convert_fn convert = (convert_fn)table[35];

            if (convert(first - second, (uint32_t *)0) > 200u) {
                const uint32_t current = *control;
                *control = current | UINT32_C(0x10);
            }
        }
    }

    table = *osi;
    return ((exit_fn)table[6])();
}
