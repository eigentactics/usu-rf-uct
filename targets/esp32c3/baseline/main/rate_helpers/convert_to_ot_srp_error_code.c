/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t convert_to_ot_srp_error_code(uint32_t error)
{
    if (error == 0u) {
        return 0u;
    }
    return error == 257u ? 3u : 1u;
}
