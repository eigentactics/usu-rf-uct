/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rotr(uint32_t value, uint32_t count)
{
    return (value >> (count & 31u)) |
           (value << ((0u - count) & 31u));
}
