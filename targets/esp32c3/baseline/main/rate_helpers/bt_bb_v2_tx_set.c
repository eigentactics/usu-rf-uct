/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_v2_tx_set(void);

/* The binary entry point consumes a0 despite the published void prototype.
 * An RV32 ILP32 uint32_t parameter captures that register on entry. */
void bt_bb_v2_tx_set_impl(uint32_t incoming_a0)
    __asm__("bt_bb_v2_tx_set");

void bt_bb_v2_tx_set_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg18 = (volatile uint32_t *)(uintptr_t)0x60011018u;
    volatile uint32_t *const reg08 = (volatile uint32_t *)(uintptr_t)0x60011008u;
    volatile uint32_t *const reg0c = (volatile uint32_t *)(uintptr_t)0x6001100cu;
    uint32_t value;

    value = *reg18;
    *reg18 = (value & 0xffff00ffu) | 0x00002800u;

    value = *reg18;
    *reg18 = (value & 0x00ffffffu) | 0x20000000u;

    value = *reg18;
    *reg18 = (value & 0xffffff00u) | 0x00000001u;

    value = *reg08;
    *reg08 = (value & 0xff81ffffu) | ((incoming_a0 << 17) & 0x007e0000u);

    value = *reg0c;
    *reg0c = (value & 0xfffff0ffu) | 0x00000100u;
}
