/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t r_lld_con_evt_canceled_cbk_hack(uint32_t);

typedef uint32_t (*ip_callback_t)(uint32_t);

uint32_t r_lld_con_evt_canceled_cbk_eco(uint32_t event)
{
    uint32_t result = r_lld_con_evt_canceled_cbk_hack(event);
    uint32_t now = ((ip_callback_t)r_ip_funcs_p[153])(result);
    uint32_t state = ((ip_callback_t)r_ip_funcs_p[583])(now);
    result = ((ip_callback_t)r_ip_funcs_p[498])(state);

    if (result > 1u) {
        uint32_t *last = (uint32_t *)((uintptr_t)state + 80u);
        if ((uint32_t)(now - *last) > 0x1900u) {
            (void)((ip_callback_t)r_ip_funcs_p[499])(result);
            uint32_t link_id = *(const uint8_t *)((uintptr_t)event + 142u);
            result = ((ip_callback_t)r_ip_funcs_p[574])(link_id);
            *last = now;
        }
    }

    return result;
}
