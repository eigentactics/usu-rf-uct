/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_finestp_et(uint32_t base, uint32_t finestp)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)(base + 4u);
    uint32_t previous = *word;

    *word = (previous & UINT32_C(0xfc00ffff))
          | ((finestp & UINT32_C(0x3ff)) << 16);

    return base;
}
