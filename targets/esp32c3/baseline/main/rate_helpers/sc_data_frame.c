/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sc_data_frame(uint32_t frame)
{
    uint32_t field = (frame >> 6) & 0xffu;
    return (field & 1u) && (field < 16u);
}
