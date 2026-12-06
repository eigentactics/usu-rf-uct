/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void chip_v7_set_chan(int32_t channel, int32_t arg);
extern int32_t check_noise_floor1(void);
extern int phy_printf(const char *, ...);

uint32_t rx_chan_noise(uint32_t channel)
{
    chip_v7_set_chan((int8_t)(uint8_t)channel, 0);

    int16_t total = 0;
    for (unsigned group = 0; group < 8; ++group) {
        int16_t minimum = 0;
        for (unsigned sample = 0; sample < 8; ++sample) {
            int32_t noise = check_noise_floor1();
            if (noise < minimum)
                minimum = (int16_t)noise;
        }
        total = (int16_t)(total + minimum);
    }

    return (uint32_t)phy_printf("%d,", (int)total);
}
