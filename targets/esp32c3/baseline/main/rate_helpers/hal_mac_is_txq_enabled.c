/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t hal_mac_is_txq_enabled(uint32_t queue)
{
    uint32_t address = (UINT32_C(0x0c0067a1) - queue) << 3;
    uint32_t value = *(volatile uint32_t *)(uintptr_t)address;

    return value >> 31;
}
