/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void force_coex_timer11_bt_v2(void);
extern void force_coex_timer11_bt_pti_v2(uint32_t);

void bt_get_channel_pwr_set(uint32_t channel, uint32_t unused)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x6000e0c4u;
    volatile uint32_t *const coex =
        (volatile uint32_t *)(uintptr_t)0x60011004u;

    (void)unused;

    *control = *control | 0x02000000u;
    *control = (*control & 0xffffff01u) | ((channel << 1) & 0xffu);
    *control = *control & 0xffff7fffu;
    *control = *control | 0x00000100u;

    while ((*control & 0x80000000u) == 0u) {
    }

    *control = *control & 0xfffffeffu;
    force_coex_timer11_bt_v2();
    force_coex_timer11_bt_pti_v2(15u);
    *coex = *coex | 0x00000300u;
}
