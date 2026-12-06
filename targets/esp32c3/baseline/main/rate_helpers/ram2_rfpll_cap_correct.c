/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern uint32_t rom2_read_pll_cap(void);
extern void rom2_write_pll_cap(uint32_t);
extern void rom2_pll_cap_mem_update(int32_t);
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

typedef uint32_t (*rfpll_status_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*rfpll_limit_fn)(int32_t, int32_t, int32_t);

static int32_t rfpll_signed_low16(uint32_t value)
{
    return (int32_t)((value & 0xffffu) ^ 0x8000u) - 0x8000;
}

static uint32_t rfpll_read_status(void)
{
    return (((rfpll_status_fn)g_phyFuns->i2c_read)(98u, 1u, 12u) >> 2) & 3u;
}

static uint32_t rfpll_limit_cap(uint32_t value)
{
    return ((rfpll_limit_fn)g_phyFuns->get_data_sat)(rfpll_signed_low16(value),
                                          511, 0) & 0xffffu;
}

uint32_t ram2_rfpll_cap_correct(uint32_t log_enabled, uint32_t use_saved_cap)
{
    uint32_t original_raw = rom2_read_pll_cap();
    int32_t original_cap = rfpll_signed_low16(original_raw);
    uint32_t initial_status = rfpll_read_status();
    uint32_t trial_status = 0;
    int32_t step = initial_status == 2u ? -2 : 2;
    int32_t final_step = 0;
    int32_t candidate = original_cap;
    int32_t attempt;
    int32_t correction = 0;

    for (attempt = 1; attempt <= 10; ++attempt) {
        uint32_t trial = rfpll_limit_cap(original_raw +
                                         (uint32_t)(attempt * step));
        candidate = rfpll_signed_low16(trial);

        if (PHY_PARAM_BYTES[801] != 0 && use_saved_cap != 0) {
            candidate = original_cap;
            break;
        }

        rom2_write_pll_cap(trial);
        ets_delay_us(20u);
        trial_status = rfpll_read_status();

        if (initial_status == 1u && trial_status == 0u)
            final_step = 2;
        else if (initial_status == 0u && trial_status == 2u)
            final_step = -6;
        else if (initial_status == 2u && trial_status == 0u)
            final_step = -4;

        if (final_step != 0)
            break;

        if (attempt == 10) {
            rom2_write_pll_cap(original_raw);
            candidate = original_cap;
            break;
        }
    }

    if (PHY_PARAM_BYTES[801] != 0 && use_saved_cap != 0) {
        uint32_t saved_cap = (uint32_t)PHY_PARAM_BYTES[802] |
                             ((uint32_t)PHY_PARAM_BYTES[803] << 8);
        rom2_write_pll_cap(saved_cap);
    } else if (final_step != 0) {
        uint32_t adjusted = rfpll_limit_cap((uint32_t)(candidate + final_step));
        candidate = rfpll_signed_low16(adjusted);
        rom2_write_pll_cap(adjusted);
        ets_delay_us(20u);

        if (rfpll_read_status() == 0u) {
            correction = rfpll_signed_low16(adjusted - original_raw);
            if (correction != 0)
                rom2_pll_cap_mem_update(correction);
        }
    }

    if (log_enabled != 0)
        phy_printf("%d,%d,%d,%d,%d,%d\n", (int)correction,
                   (int)original_cap, (int)candidate, (int)attempt,
                   (int)initial_status, (int)trial_status);

    return (uint32_t)correction;
}
