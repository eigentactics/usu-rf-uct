/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void set_channel_rfpll_freq(uint32_t, uint32_t, uint32_t);
extern void rfcal_pwrctrl(uint32_t, uint8_t *, uint32_t, uint32_t,
                         uint8_t *, uint32_t, int32_t, uint32_t);

typedef void (*phy_slot_69_fn)(uint8_t *, uint32_t);
typedef uint32_t (*phy_slot_109_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t tx_ict_stg0_cal(void)
{
    uint8_t initial = 56;

    set_channel_rfpll_freq(1, phy_param.init_data_param[1], 0);
    ((phy_slot_69_fn)g_phyFuns->set_txcap_reg)(phy_param.cct[0], 1);

    uint32_t param828 = (uint32_t)PHY_PARAM_BYTES[828] |
                        ((uint32_t)PHY_PARAM_BYTES[829] << 8);
    rfcal_pwrctrl(128, &initial, 1, 40, phy_param.wifi_cal_atten,
                  param828, (int32_t)(int8_t)PHY_PARAM_BYTES[216], 0);

    int32_t sample = (int8_t)phy_param.wifi_cal_atten[0];
    uint8_t setting;

    if (sample > 0) {
        setting = (uint8_t)(8 - 2 * (sample / 6));
        if (setting < 6)
            setting = 6;
    } else {
        setting = (uint8_t)(8 - 2 * (sample / 6 - 1));
        if (setting > 14)
            setting = 14;
    }

    uint32_t value = (PHY_PARAM_BYTES[191] & 0xf0u) | setting;
    phy_slot_109_fn finish = (phy_slot_109_fn)g_phyFuns->i2c_write;
    PHY_PARAM_BYTES[191] = (uint8_t)value;
    return finish(107, 0, 3, value);
}
