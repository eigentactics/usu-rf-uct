/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

extern void set_channel_rfpll_freq(int32_t, uint32_t, uint32_t);
extern void rfcal_pwrctrl(uint32_t, uint8_t *, uint32_t, uint32_t,
                         uint8_t *, uint32_t, int32_t, uint32_t);

typedef void (*channel_cal_fn)(uint8_t *, uint32_t);
typedef uint32_t (*limit_fn)(int32_t, int32_t, int32_t);

static int32_t sign_extend_byte(uint8_t value)
{
    return (int32_t)value - (value >= 128u ? 256 : 0);
}

uint32_t tx_pwctrl_init_cal(uint32_t mode, uint32_t result_addr,
                            uint32_t power_addr, uint32_t sample_addr)
{
    static const uint8_t channels[] = { 1, 6, 11 };
    uint8_t *result = (uint8_t *)(uintptr_t)result_addr;
    uint8_t *power = (uint8_t *)(uintptr_t)power_addr;
    uint8_t target = 56;
    uint32_t cal_arg = mode ? 32u : 128u;
    uint32_t step = mode ? 6u : 40u;
    int32_t center = mode ? 16 : 11;
    int32_t low = mode ? 8 : 4;
    int32_t high = mode ? 32 : 24;

    if ((uint8_t)(phy_param.cal_mode - 16) <= 1u)
        target = 20;

    if (mode != 0)
        ((channel_cal_fn)g_phyFuns->set_txcap_reg)(phy_param.cct[0], 6);

    for (uint32_t i = 0; i < 3; ++i) {
        uint8_t channel = channels[i];
        set_channel_rfpll_freq(sign_extend_byte(channel), phy_param.init_data_param[1], 0);

        if (mode == 0)
            ((channel_cal_fn)g_phyFuns->set_txcap_reg)(phy_param.cct[0], channel);

        uint8_t *sample = (uint8_t *)(uintptr_t)(sample_addr + i);
        int32_t previous = sign_extend_byte(PHY_PARAM_BYTES[216]);
        uint32_t param = (uint32_t)PHY_PARAM_BYTES[828]
                       | ((uint32_t)PHY_PARAM_BYTES[829] << 8);
        rfcal_pwrctrl(cal_arg, &target, 1, step, sample, param, previous, 0);

        uint8_t measured = *sample;
        result[i] = measured;
        PHY_PARAM_BYTES[216] = (uint8_t)(measured + step);
    }

    int32_t first = sign_extend_byte(result[0]);
    if (first >= low && first <= high) {
        *power = target;
        return (uint32_t)first;
    }

    uint32_t adjustment = (uint8_t)((limit_fn)g_phyFuns->get_data_sat)(
        sign_extend_byte((uint8_t)(first - center)), 40, -40);
    *power = (uint8_t)(target + adjustment);
    result[0] = (uint8_t)((uint32_t)result[0] - adjustment);
    result[1] = (uint8_t)((uint32_t)result[1] - adjustment);
    uint32_t ret = (uint32_t)result[2] - adjustment;
    result[2] = (uint8_t)ret;
    return ret;
}
