/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;
extern void **r_ip_funcs_p;

uint32_t r_lld_cca_scst_timeout_check(uint32_t index, uint32_t now)
{
    uint32_t result = index * UINT32_C(12);
    const uint32_t env = p_lld_cca;
    const uint32_t entries =
        *(const volatile uint32_t *)(uintptr_t)(env + UINT32_C(40));
    const uint32_t entry = entries + result;
    volatile uint8_t *const flags = (volatile uint8_t *)(uintptr_t)entry;

    if ((*flags & UINT8_C(0x80)) != 0) {
        const uint32_t start =
            *(const volatile uint32_t *)(uintptr_t)(entry + UINT32_C(4));
        const uint32_t interval =
            *(const volatile uint16_t *)(uintptr_t)(env + UINT32_C(14));
        const uint32_t adjustment =
            *(const volatile uint16_t *)(uintptr_t)(env + UINT32_C(20));
        const uint32_t elapsed = (now - start) & UINT32_C(0x0fffffff);
        const uint32_t limit =
            (interval / UINT32_C(10) - adjustment) * UINT32_C(2);

        if (elapsed > limit) {
            typedef uint32_t (*callback_t)(uint32_t);
            callback_t callback = (callback_t)r_ip_funcs_p[606];

            result = callback(UINT32_C(1));
            *flags = (uint8_t)((*flags & UINT8_C(0x7f)) | UINT8_C(0x10));
        }
    }

    return result;
}
