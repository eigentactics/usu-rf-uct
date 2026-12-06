/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_set_finestp_et(uint32_t address, uint32_t finestp)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)(address + UINT32_C(4));
    uint32_t old = *word;

    *word = (old & UINT32_C(0xfc00ffff)) |
            ((finestp << 16) & UINT32_C(0x03ff0000));

    return address;
}
