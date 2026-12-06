/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern void txcal_debuge_mode(void);
extern void txcal_work_mode(void);
extern void chip_v7_set_chan(int32_t channel, int32_t option);
extern void rfcal_pwrctrl(uint32_t mode, uint8_t *setting, uint32_t count,
                         int32_t reference, int8_t *result, uint32_t parameter,
                         int32_t attenuation, uint32_t option);
extern int phy_printf(const char *, ...);

uint32_t tx_chan_atten(void)
{
    struct {
        uint8_t setting;
        int8_t results[14];
    } calibration;
    int32_t attenuation = 60;
    int printed = 0;

    calibration.setting = 56;
    txcal_debuge_mode();

    for (int32_t channel = 1; channel <= 14; ++channel) {
        chip_v7_set_chan(channel, 0);
        uint32_t parameter = (uint32_t)phy_param[828] |
                             ((uint32_t)phy_param[829] << 8);
        int8_t *result = &calibration.results[channel - 1];
        rfcal_pwrctrl(128, &calibration.setting, 1, 40, result, parameter,
                      attenuation, 0);
        attenuation = (int32_t)*result + 40;
        if (attenuation > 127)
            attenuation -= 256;
    }

    txcal_work_mode();

    for (unsigned i = 0; i < 14; ++i)
        printed = phy_printf("%d,", (int)calibration.results[i]);

    return (uint32_t)printed;
}
