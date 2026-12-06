/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_adv_delay_dis[];
extern uint32_t r_lld_adv_evt_canceled_cbk(uint32_t);

uint32_t r_lld_adv_evt_canceled_cbk_hack(uint32_t event)
{
    volatile uint8_t *const delay_disabled = g_adv_delay_dis;

    if (event != 0)
        *delay_disabled = 1;

    uint32_t result = r_lld_adv_evt_canceled_cbk(event);

    if (event != 0)
        *delay_disabled = 0;

    return result;
}
