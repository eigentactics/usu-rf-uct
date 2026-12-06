/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_tx_cca_set(uint32_t a0, uint32_t a1, uint32_t a2,
                      uint32_t a3, uint32_t a4, uint32_t a5,
                      uint32_t a6, uint32_t a7, uint32_t a8,
                      uint32_t a9)
{
    volatile uint32_t *const reg_b8 = (volatile uint32_t *)(uintptr_t)0x600110b8u;
    volatile uint32_t *const reg_bc = (volatile uint32_t *)(uintptr_t)0x600110bcu;

    *reg_b8 = (*reg_b8 & 0x7fffffffu) | (a0 ? 0x80000000u : 0u);
    *reg_b8 = (*reg_b8 & 0xfffffe01u) | ((a1 << 1) & 0x000001feu);
    *reg_b8 |= 0x00000001u;

    *reg_bc = (*reg_bc & 0xbfffffffu) | (a2 ? 0x40000000u : 0u);
    *reg_bc = (*reg_bc & 0xc3ffffffu) | ((a3 << 26) & 0x3c000000u);
    *reg_bc = (*reg_bc & 0xfc3fffffu) | ((a4 << 22) & 0x03c00000u);
    *reg_bc = (*reg_bc & 0xffdfffffu) | (a5 ? 0x00200000u : 0u);
    *reg_bc = (*reg_bc & 0xffe01fffu) | ((a6 << 13) & 0x001fe000u);
    *reg_bc = (*reg_bc & 0xffffefffu) | (a7 ? 0x00001000u : 0u);
    *reg_bc = (*reg_bc & 0xfffff0ffu) | ((a8 << 8) & 0x00000f00u);
    *reg_bc = (*reg_bc & 0xffffff0fu) | ((a9 << 4) & 0x000000f0u);
    *reg_bc |= 0x80000000u;
}
