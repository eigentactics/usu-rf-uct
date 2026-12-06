/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void chip_v7_set_chan(int8_t channel, int32_t secondary);
extern int32_t check_noise_floor1(void);
extern int phy_printf(const char *format, ...);

static int32_t sign_extend_low16(int32_t value)
{
    uint32_t low = (uint32_t)value & UINT32_C(0xffff);
    return (int32_t)(low ^ UINT32_C(0x8000)) - INT32_C(0x8000);
}

uint32_t rx_chan_noise_all(void)
{
    int16_t channel_noise[14];
    int32_t lowest = 0;

    for (int channel = 1; channel <= 14; ++channel) {
        chip_v7_set_chan((int8_t)channel, 0);

        int32_t sum = 0;
        for (int group = 0; group < 4; ++group) {
            int32_t minimum = 0;
            for (int sample = 0; sample < 4; ++sample) {
                int32_t reading = check_noise_floor1();
                minimum = sign_extend_low16(reading < minimum ? reading : minimum);
            }
            sum = sign_extend_low16(sum + minimum);
        }

        channel_noise[channel - 1] = (int16_t)sum;
        if (sum < lowest)
            lowest = sum;
    }

    phy_printf("%d,", (int)lowest);

    int result = 0;
    for (int i = 0; i < 14; ++i)
        result = phy_printf("%d,", (int)channel_noise[i]);

    return (uint32_t)result;
}
