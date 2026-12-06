/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_bt_bb_intr_mask_set(uint32_t mask)
{
    *(volatile uint32_t *)(uintptr_t)0x60011084u = mask;
    return mask;
}
