/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t tsens_dac_to_index(uint32_t dac)
{
    switch (dac) {
    case 5:  return 0;
    case 7:  return 1;
    case 15: return 2;
    case 11: return 3;
    case 10: return 4;
    default: return 5;
    }
}
