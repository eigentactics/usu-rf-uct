/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t sc_start_frame(uint32_t);

uint32_t sc_get_group_index(uint32_t frame)
{
    if (sc_start_frame(frame) != 0)
        return 0;

    return ((frame - 127u) << 3) & 0xffu;
}
