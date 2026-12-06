/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_lld_test_freq2chnl(uint32_t freq)
{
    switch (freq) {
    case 0:
        return 37;
    case 12:
        return 38;
    case 39:
        return 39;
    default:
        return (uint8_t)(freq - (freq <= 11u ? 1u : 2u));
    }
}
