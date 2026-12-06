/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_set_status_et(uint32_t address, uint32_t status)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)address;
    uint32_t current = *word;

    *word = (current & ~UINT32_C(0x38)) | ((status & UINT32_C(7)) << 3);
    return address;
}
