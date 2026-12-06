/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t sc_is_invalid_pkg(uint32_t value)
{
    return (uint32_t)(value - UINT32_C(127)) >= UINT32_C(1074);
}
