/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void rom1_bt_set_tx_gain(uint32_t);
extern void bt_txpwr_freq(int8_t *);
extern int phy_printf(const char *, ...);

uint32_t esp_set_bt_correct(uint32_t index, uint32_t offset)
{
    uint8_t *const atten = phy_param + 377;
    const uint8_t delta = (uint8_t)offset;
    uint8_t saved[3];

    for (unsigned i = 0; i < 3; ++i) {
        saved[i] = atten[i];
        atten[i] = (uint8_t)(saved[i] + delta);
    }

    rom1_bt_set_tx_gain(0);
    bt_txpwr_freq((int8_t *)atten);

    const int cal_power = (int8_t)phy_param[380];
    const int selected_atten = (int8_t)phy_param[377u + index];
    const int result = phy_printf("offset:%d,atten:%d,cal_power:%d\n",
                                  (int)(int32_t)offset, selected_atten,
                                  cal_power);

    for (unsigned i = 0; i < 3; ++i)
        atten[i] = saved[i];

    return (uint32_t)result;
}
