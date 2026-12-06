/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t esp_ble_internal_test_reset(uint32_t);

uint32_t esp_vshci_init(uint32_t arg)
{
    uint32_t phase = (arg - UINT32_C(1)) & UINT32_C(0xff);

    if (phase > 1)
        return phase;

    typedef uint32_t (*init_callback_t)(uint32_t, uint32_t, uint32_t);
    init_callback_t init_callback = (init_callback_t)r_ip_funcs_p[330];

    return esp_ble_internal_test_reset(init_callback(0, 0, 0));
}
