/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern void rfpll_set_freq(uint32_t, uint32_t, uint32_t, uint32_t);
extern void write_rfpll_sdm(uint32_t);
extern void restart_cal(void);
extern void wait_rfpll_cal_end(void);
extern uint32_t rfpll_cap_init_cal(void);

typedef void (*rfpll_reg_write_fn)(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

uint32_t set_rfpll_freq(uint32_t arg0, uint32_t arg1,
                       uint32_t arg2, uint32_t arg3)
{
    rfpll_reg_write_fn reg_write = (rfpll_reg_write_fn)g_phyFuns->i2c_write_mask;

    reg_write(98u, 1u, 11u, 6u, 6u, 0u);
    rfpll_set_freq(arg1, arg0, arg2, arg3);
    write_rfpll_sdm(arg3);
    restart_cal();
    wait_rfpll_cal_end();
    ets_delay_us(5u);
    return rfpll_cap_init_cal();
}
