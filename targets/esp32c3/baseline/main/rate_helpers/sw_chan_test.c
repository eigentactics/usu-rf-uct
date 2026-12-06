/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rftest_set_chan(uint8_t channel, uint32_t secondary);
extern void beacon_print(uint32_t arg);
extern int phy_printf(const char *format, ...);

uint32_t sw_chan_test(uint32_t first_channel, uint32_t last_channel,
                      uint32_t loop_count, uint32_t beacon_arg)
{
    volatile const uint32_t *const timer =
        (volatile const uint32_t *)(uintptr_t)0x60035000u;
    uint32_t channel = first_channel;
    uint32_t result = first_channel;

    for (int32_t i = 0; i < (int32_t)loop_count; ++i) {
        uint32_t before = *timer;
        rftest_set_chan((uint8_t)channel, 0);
        uint32_t after = *timer;

        beacon_print(beacon_arg);
        result = (uint32_t)phy_printf(
            "loop= %d, chan= %d, time: %d, %d\n",
            (int)i, (int)channel, (int)before, (int)after);

        channel = (channel == last_channel) ? first_channel : channel + 1u;
    }

    return result;
}
