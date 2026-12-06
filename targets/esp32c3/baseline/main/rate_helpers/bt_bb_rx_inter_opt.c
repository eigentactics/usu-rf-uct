/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t phy_param[844];

void bt_bb_rx_inter_opt(void)
{
    volatile uint32_t *const reg_11858 = (volatile uint32_t *)(uintptr_t)0x60011858u;
    volatile uint32_t *const reg_1185c = (volatile uint32_t *)(uintptr_t)0x6001185cu;
    volatile uint32_t *const reg_11864 = (volatile uint32_t *)(uintptr_t)0x60011864u;
    volatile uint32_t *const reg_11868 = (volatile uint32_t *)(uintptr_t)0x60011868u;
    uint32_t value;

    memcpy(&value, phy_param + 0x340, sizeof value);
    *reg_11858 = value;
    *reg_1185c = value;
    *reg_11864 = 0x404u;
    value = *reg_11868;
    *reg_11868 = value & 0xffffcfdfu;
}
