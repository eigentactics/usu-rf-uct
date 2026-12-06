/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void force_coex_timer11_bt_pti_v2(uint32_t);

void bt_get_channel_pwr_unset(void)
{
    volatile uint32_t *const reg_60011004 =
        (volatile uint32_t *)(uintptr_t)0x60011004u;
    volatile uint32_t *const reg_6000e0c4 =
        (volatile uint32_t *)(uintptr_t)0x6000e0c4u;

    *reg_60011004 &= UINT32_C(0xfffffcff);
    force_coex_timer11_bt_pti_v2(0);
    *reg_6000e0c4 &= UINT32_C(0xfdffffff);
}
