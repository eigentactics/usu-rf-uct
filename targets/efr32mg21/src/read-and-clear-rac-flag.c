/*
 * Reconstructed EFR32xG21 RAIL RAC scratch-flag accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define RAC_SR0 (*(const volatile uint32_t *)UINT32_C(0xb8020070))
#define RAC_SR0_CLEAR (*(volatile uint32_t *)UINT32_C(0xb8022070))

uint32_t sli_rail_1debf3979df3644830aae43bd0f04ec3(void)
{
    uint32_t flags = RAC_SR0;
    RAC_SR0_CLEAR = UINT32_C(1) << 19;
    return (flags >> 19) & 1;
}
