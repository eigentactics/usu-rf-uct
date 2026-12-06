/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t dreg_1p1_data[3];
extern uint8_t xtal_dphase_data[3];
extern uint8_t div_adc_data[3];
extern uint8_t rx_cal_flag[3];
extern int phy_printf(const char *, ...);

uint32_t rx_cal_print_data(void)
{
    static const char formats[] = "%d,\0\n";
    uint8_t *const groups[] = {
        dreg_1p1_data, xtal_dphase_data, div_adc_data, rx_cal_flag
    };

    for (unsigned i = 0; i < 4; ++i) {
        for (unsigned j = 0; j < 3; ++j) {
            phy_printf(formats, (int)groups[i][j]);
        }
    }

    return (uint32_t)phy_printf(formats + 4);
}
