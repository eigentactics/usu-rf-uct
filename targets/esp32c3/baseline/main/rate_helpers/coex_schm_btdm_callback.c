/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t btdm_controller_is_enabled(void);
extern void **r_plf_funcs_p;

uint32_t coex_schm_btdm_callback(uint32_t event)
{
    if (btdm_controller_is_enabled() != 0 && event == 0) {
        typedef void (*platform_callback_t)(uint32_t, uint32_t);
        platform_callback_t callback = (platform_callback_t)r_plf_funcs_p[68];
        callback(1, 0);
    }

    return 0;
}
