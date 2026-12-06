/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t intr_time_lo;
extern void dig_gpio_out(uint32_t, uint32_t, uint32_t);
extern void ram2_rfpll_cap_track(uint32_t);
extern uint32_t slp_cnt_wakeup(uint32_t, uint32_t);

uint32_t phy_timer_funs_test(void)
{
    dig_gpio_out(20u, 1u, 3u);
    ram2_rfpll_cap_track(0u);
    dig_gpio_out(20u, 0u, 3u);
    return slp_cnt_wakeup(0u, intr_time_lo);
}
