/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sc_get_data_index(uint32_t value)
{
    return ((value >> 7) & 15u) + 1u;
}
