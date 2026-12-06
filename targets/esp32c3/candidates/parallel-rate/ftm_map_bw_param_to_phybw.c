/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ftm_map_bw_param_to_phybw(uint32_t bw_param)
{
    /* Only the low byte participates in the comparison. */
    uint8_t low_byte = (uint8_t)bw_param;

    return (low_byte == 11u || low_byte == 12u) ? 2u : 1u;
}
