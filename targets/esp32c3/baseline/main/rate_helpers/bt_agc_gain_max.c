/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_agc_gain_max(uint32_t gain)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60011850);
    const uint32_t field = gain & UINT32_C(0x7f);
    uint32_t value;

    value = *reg;
    *reg = (value & UINT32_C(0xffe03fff)) | (field << 14);

    value = *reg;
    *reg = (value & UINT32_C(0xffffc07f)) | (field << 7);

    value = *reg;
    *reg = (value & UINT32_C(0xffffff80)) | field;
}
