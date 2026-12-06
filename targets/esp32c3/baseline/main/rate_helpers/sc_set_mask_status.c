/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sc_v2_mask_data;

uint32_t sc_set_mask_status(uint32_t mask, uint32_t status)
{
    uint32_t keep = ~mask;
    sc_v2_mask_data = (uint8_t)((sc_v2_mask_data & keep) | status);
    return keep;
}
