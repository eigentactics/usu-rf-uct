/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_dpo_set(void)
{
    volatile uint32_t *const reg38 = (volatile uint32_t *)(uintptr_t)0x60011038u;
    volatile uint32_t *const reg24 = (volatile uint32_t *)(uintptr_t)0x60011024u;
    volatile uint32_t *const reg20 = (volatile uint32_t *)(uintptr_t)0x60011020u;
    volatile uint32_t *const reg28 = (volatile uint32_t *)(uintptr_t)0x60011028u;

    *reg38 = (*reg38 & 0xfffff87fu) | 0x00000300u;
    *reg24 = (*reg24 & 0x87ffffffu) | 0x30000000u;
    *reg20 = (*reg20 & 0xfffc3fffu) | 0x00018000u;
    *reg20 = (*reg20 & 0xffffc3ffu) | 0x00001800u;
    *reg20 = (*reg20 & 0xffffffc0u) | 0x00000006u;
    *reg24 = *reg24 & 0xfffffffdu;
    *reg28 = (*reg28 & 0xffffffcfu) | 0x00000020u;
}
