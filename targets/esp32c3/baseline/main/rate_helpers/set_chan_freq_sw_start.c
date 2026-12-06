/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"
#include "phy/phy_param.h"
extern void correct_rfpll_offset(uint32_t, uint32_t, uint8_t *);
extern void wait_freq_set_busy(void);
extern uint32_t rom2_read_pll_cap(void);

typedef uint16_t phy_halfword_t __attribute__((__may_alias__));

uint32_t set_chan_freq_sw_start(uint32_t channel, uint32_t arg1, uint32_t arg2)
{
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0xc4u);
    volatile uint32_t *const frequency = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x150u);
    volatile uint32_t *const status = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x168u);
    volatile uint32_t *const readback = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x170u);

    *control = *control & ~UINT32_C(0x100);
    correct_rfpll_offset(arg1, arg2, PHY_PARAM_BYTES + 0xe2);

    *frequency = (*frequency & UINT32_C(0xf00fffff)) | (channel << 20);
    *control = (*control & ~UINT32_C(0xff)) |
               ((channel << 1) & UINT32_C(0xff));

    for (unsigned attempt = 0; attempt < 3; ++attempt) {
        wait_freq_set_busy();
        while ((*status & UINT32_C(0x80000000)) != 0) {
        }

        *control = *control | UINT32_C(0x100);
        *control = *control & ~UINT32_C(0x100);
        ets_delay_us(1);

        wait_freq_set_busy();
        while ((*status & UINT32_C(0x80000000)) != 0) {
        }

        if (((*readback >> 17) & UINT32_C(0x7f)) == channel)
            break;
    }

    uint32_t cap = rom2_read_pll_cap();
    *(volatile phy_halfword_t *)(PHY_PARAM_BYTES + 0x322) = (uint16_t)cap;
    return cap;
}
