/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void chip_v7_set_chan(int8_t channel, uint32_t mode);
extern int32_t check_noise_floor1(void);
extern int phy_printf(const char *, ...);

uint32_t noise_init_check(uint32_t set_channel)
{
    for (int8_t channel = 1; channel < 16; channel += 5) {
        if (set_channel != 0)
            chip_v7_set_chan(channel, 0);

        int32_t first = check_noise_floor1();
        int32_t second = check_noise_floor1();
        int32_t third = check_noise_floor1();

        phy_printf("%d,%d,%d;;;", (int)first, (int)second, (int)third);
    }

    return (uint32_t)phy_printf("\n");
}
