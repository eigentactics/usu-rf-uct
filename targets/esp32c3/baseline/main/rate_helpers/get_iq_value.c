/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t get_iq_value(uint32_t address, uint32_t packed, uint32_t wide_i)
{
    uint8_t *out = (uint8_t *)(uintptr_t)address;
    uint32_t i_sign = wide_i ? 32u : 16u;
    uint32_t i = (packed >> 6) & ((i_sign << 1) - 1u);
    uint32_t q = packed & 63u;

    out[0] = (uint8_t)((i ^ i_sign) - i_sign);
    out[1] = (uint8_t)((q ^ 32u) - 32u);
    return address;
}
