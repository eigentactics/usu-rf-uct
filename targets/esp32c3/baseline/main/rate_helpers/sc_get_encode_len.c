/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;

uint32_t sc_get_encode_len(void)
{
    unsigned char *const data = g_config_data;
    uint32_t cached = data[0xA39];
    uint32_t blocks;

    if (cached != 0)
        return cached;

    if (data[0xA38] == 0) {
        uint32_t count = data[0xA37];

        if (count == 0)
            return 0;

        uint32_t length = count * 8u;
        data[0xA39] = (uint8_t)length;
        return length;
    }

    uint32_t mode = data[0xAF4];

    if (mode != 0) {
        blocks = (data[0xA3D] + 4u) / 5u;
        if (mode == 2)
            blocks += 4u;
    } else {
        uint32_t flag1 = data[0xA3C];
        uint32_t flag2 = data[0xA42];
        uint32_t first = data[0xA3B];

        if (flag1 != 0) {
            uint32_t second = data[0xA41];

            blocks = (first + 4u) / 5u;
            blocks += flag2 != 0 ? (second + 4u) / 5u
                                 : (second + 5u) / 6u;
        } else if (flag2 != 0) {
            blocks = (first + 5u) / 6u + (first + 4u) / 5u;
        } else {
            blocks = (first + data[0xA41] + 5u) / 6u;
        }
    }

    uint32_t tail_flag = data[0xA40];
    uint32_t tail = data[0xA3F];
    uint32_t tail_blocks = tail_flag != 0 ? (tail + 4u) / 5u
                                         : (tail + 5u) / 6u;

    return (uint32_t)(uint8_t)(blocks * 8u) + 8u
         + (uint32_t)(uint8_t)(tail_blocks * 8u);
}
