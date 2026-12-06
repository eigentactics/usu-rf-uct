/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void set_rf_freq_offset(uint32_t, uint32_t, uint32_t);
extern void target_power_backoff(int32_t);
extern uint32_t start_tx_tone_step(uint32_t, uint32_t, uint32_t,
                                   uint32_t, uint32_t, uint32_t);

static int32_t sign_extend_byte(uint32_t value)
{
    return (int32_t)((value & 0xffu) ^ 0x80u) - 0x80;
}

uint32_t phy_txtone_start(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    typedef void (*toggle_fn)(uint32_t);
    typedef uint32_t (*power_fn)(int32_t, uint32_t, uint32_t);

    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)DR_REG_FE_BASE;
    int32_t backoff = (int32_t)(((arg2 - 12u) & 0xffffu) ^ 0x8000u) - 0x8000;

    set_rf_freq_offset(phy_param.init_data_param[1], arg0, arg1);

    if (backoff > 127)
        backoff = 127;
    target_power_backoff(sign_extend_byte((uint32_t)backoff));

    uint32_t initial = *reg;
    uint32_t current = *reg;
    *reg = current | 2u;

    uint32_t field = (((initial >> 18) & 0xffu) + 9u) << 10;
    current = *reg;
    *reg = (current & 0xfffc03ffu) | (field & 0x0003fc00u);

    ((toggle_fn)g_phyFuns->force_txon)(0u);
    ((toggle_fn)g_phyFuns->force_txon)(1u);

    int32_t power = 40 - sign_extend_byte(phy_param.wifi_diggain[9]);
    uint32_t tone = ((power_fn)g_phyFuns->get_data_sat)(power, 120u, 0u);

    return start_tx_tone_step(1u, 0u, tone & 0xffu, 0u, 0u, 0u);
}
