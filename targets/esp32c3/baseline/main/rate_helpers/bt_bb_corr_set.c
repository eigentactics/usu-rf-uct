/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_corr_set(void)
{
    volatile uint32_t *const reg64 =
        (volatile uint32_t *)(uintptr_t)0x60011064u;
    volatile uint32_t *const reg68 =
        (volatile uint32_t *)(uintptr_t)0x60011068u;

    *reg64 = (*reg64 & 0xfc0fffffu) | 0x00200000u;
    *reg64 = (*reg64 & 0xfff03fffu) | 0x00008000u;
    *reg64 = (*reg64 & 0xffffc0ffu) | 0x00000900u;
    *reg64 = (*reg64 & 0xffffff03u) | 0x00000004u;

    *reg68 = (*reg68 & 0x03ffffffu) | 0x10000000u;
    *reg68 = (*reg68 & 0xfffff81fu) | 0x00000060u;
    *reg68 = (*reg68 & 0xfc0fffffu) | 0x00d00000u;
    *reg68 = (*reg68 & 0xfff00fffu) | 0x000a1000u;
    *reg68 = *reg68 | 0x00000800u;
}
