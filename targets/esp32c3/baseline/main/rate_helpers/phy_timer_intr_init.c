/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t intr_time_lo;

extern uint32_t rtc_clk_cal(uint32_t cal_clk, uint32_t slowclk_cycles);
extern uint64_t rtc_time_us_to_slowclk(uint64_t time_us, uint32_t period);
extern void phy_timer_funs_test(void);
extern void intr_enable(uint32_t intr_num, void (*handler)(void));
extern void enable_rtc_time_int(uint32_t enable);
extern void slp_cnt_wakeup(uint32_t high, uint32_t low);
extern uint32_t dig_gpio_out(uint32_t gpio, uint32_t value, uint32_t mode);

uint32_t phy_timer_intr_init(uint32_t time_us)
{
    uint32_t period = rtc_clk_cal(0, 128);
    uint32_t ticks = (uint32_t)rtc_time_us_to_slowclk((uint64_t)time_us, period);

    intr_enable(30, phy_timer_funs_test);
    enable_rtc_time_int(1);
    slp_cnt_wakeup(0, ticks);
    intr_time_lo = ticks;

    return dig_gpio_out(20, 0, 3);
}
