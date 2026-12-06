/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void phy_freq_correct(int32_t enable, int32_t offset);
extern void set_channel_rfpll_freq(int32_t channel, uint32_t mode,
                                  int32_t offset);

typedef uint16_t phy_halfword __attribute__((__may_alias__));
typedef uint32_t (*save_fn)(uint32_t);
typedef void (*hook_fn)(void);
typedef uint32_t (*restore_fn)(uint32_t);

static int32_t sign_extend(uint32_t value, uint32_t sign_bit)
{
    return (int32_t)(value ^ sign_bit) - (int32_t)sign_bit;
}

uint32_t chip_v7_set_chan_offset(uint32_t input)
{
    uint32_t saved = ((save_fn)g_phyFuns->enter_critical_phy)(input);
    volatile uint8_t *params = PHY_PARAM_BYTES;
    volatile phy_halfword *offset_reg =
        (volatile phy_halfword *)(PHY_PARAM_BYTES + 224);
    uint16_t rounded = (uint16_t)((input + 2u) & ~UINT32_C(3));

    *offset_reg = rounded;
    if (params[286] != 0) {
        int32_t adjustment = sign_extend(params[287], 0x80u);
        *offset_reg = (uint16_t)(sign_extend(rounded, 0x8000u) +
                                 adjustment * 8);
    }

    phy_freq_correct(1, sign_extend(*offset_reg, 0x8000u));
    ((hook_fn)g_phyFuns->disable_wifi_agc)();

    int32_t offset = sign_extend(*offset_reg, 0x8000u);
    uint32_t mode = params[offsetof(struct phy_param, init_data_param) + 1];
    int32_t channel = sign_extend(params[offsetof(struct phy_param, channel)], 0x80u);
    set_channel_rfpll_freq(channel, mode, offset);

    ((hook_fn)g_phyFuns->enable_wifi_agc)();
    return ((restore_fn)g_phyFuns->exit_critical_phy)(saved);
}
