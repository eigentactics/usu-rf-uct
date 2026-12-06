/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;
extern int sc_printf(const char *, ...);

uint32_t sc_start_frame(uint32_t frame)
{
    if (frame == 1048u)
        return 1u;

    unsigned char *config = g_config_data;
    unsigned int total_seq = config[2615];

    if (total_seq != 0u)
        return frame == 1071u + total_seq;

    if ((uint16_t)(frame - 1073u) > 37u)
        return 0u;

    unsigned int hint = config[2617];
    if (hint != 0u) {
        total_seq = hint >> 3;
        config[2615] = (unsigned char)total_seq;
        return frame == 1071u + total_seq;
    }

    int new_total_seq = (uint8_t)(frame - 47u);
    config[2615] = (unsigned char)new_total_seq;
    sc_printf("total_seq: %d\r\n", new_total_seq);
    return 1u;
}
