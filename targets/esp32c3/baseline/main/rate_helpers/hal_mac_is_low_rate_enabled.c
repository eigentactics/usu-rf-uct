/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t hal_mac_is_low_rate_enabled(void)
{
    uint32_t control = *(volatile uint32_t *)(uintptr_t)0x6001C860u;

    if ((control & 0xC00u) != 0xC00u)
        return 0u;

    uint32_t status = *(volatile uint32_t *)(uintptr_t)0x6001C87Cu;
    return (status >> 11) & 1u;
}
