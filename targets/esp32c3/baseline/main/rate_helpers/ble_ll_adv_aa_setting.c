/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_adv_aa_setting(void *aa_low, uint32_t aa_high)
{
    typedef void *(*get_context_fn)(uint32_t, uint32_t);

    if (aa_low == 0 || aa_high == 0)
        return 1;

    get_context_fn get_context = (get_context_fn)r_ip_funcs_p[581];
    unsigned char *context = get_context(1u, aa_high);

    *(volatile uint16_t *)(context + 16) = (uint16_t)(uintptr_t)aa_low;
    *(volatile uint16_t *)(context + 18) = (uint16_t)aa_high;

    return 0;
}
