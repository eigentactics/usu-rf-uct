/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void chip_v7_set_chan(int32_t channel, uint32_t secondary);
extern void ets_delay_us(uint32_t us);
extern int32_t read_hw_noisefloor(void);
extern int phy_printf(const char *, ...);
extern uint32_t GetStopCmd(void);

uint32_t test_noise_floor(uint32_t channel, uint32_t delay_count)
{
    int32_t signed_channel = (int32_t)(channel & UINT32_C(0xff));
    if (signed_channel >= 128)
        signed_channel -= 256;

    chip_v7_set_chan(signed_channel, 0);

    uint32_t stop;
    do {
        for (uint32_t i = 0; i != delay_count; ++i)
            ets_delay_us(1000);

        int32_t noise = read_hw_noisefloor();
        phy_printf("noise: %d\n", (int)noise);
        stop = GetStopCmd();
    } while (stop != 0);

    return stop;
}
