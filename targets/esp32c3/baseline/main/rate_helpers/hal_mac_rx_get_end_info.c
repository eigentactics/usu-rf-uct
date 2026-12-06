/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_mac_rx_get_end_info(uint32_t *out0, uint32_t *out1,
                             uint32_t *out2, uint32_t *out3,
                             uint32_t *out4, uint32_t *out5)
{
    *out0 = *(volatile uint32_t *)(uintptr_t)0x60033d50u;
    *out1 = *(volatile uint32_t *)(uintptr_t)0x60033d54u;
    *out2 = *(volatile uint32_t *)(uintptr_t)0x600330a8u & 0xffu;
    *out3 = *(volatile uint32_t *)(uintptr_t)0x6003331cu;
    *out4 = *(volatile uint32_t *)(uintptr_t)0x60033318u;
    *out5 = *(volatile uint32_t *)(uintptr_t)0x60033314u;
}
