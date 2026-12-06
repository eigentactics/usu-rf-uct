/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern int phy_printf(const char *, ...);

/* The original code reads a 42-byte table starting at this linker symbol. */
extern const unsigned char cbw20_limits[42] __asm__("chip7_phy_init_ctrl");

uint32_t flash_init_param_print(uint32_t enable)
{
    if (enable == 0)
        return 0;

    uint32_t result = 0;
    for (int i = 0; i < 14; ++i)
        result = (uint32_t)phy_printf("PWR: %d, %d\n",
                                      i, (int)(int8_t)phy_param[244 + i]);

    if (phy_param[260] != 0) {
        for (int i = 0; i < 42; ++i)
            result = (uint32_t)phy_printf("limit_cbw20: %d, %d\n",
                                          i, cbw20_limits[i] >> 2);

        for (int i = 0; i < 9; ++i)
            result = (uint32_t)phy_printf("limit_cbw40: %d, %d\n",
                                          i, phy_param[261 + i] >> 2);
    }

    if (phy_param[286] != 0)
        return (uint32_t)phy_printf("force_freq_offset_num=%d*8khz\n",
                                    (int)(int8_t)phy_param[287]);

    return result;
}
