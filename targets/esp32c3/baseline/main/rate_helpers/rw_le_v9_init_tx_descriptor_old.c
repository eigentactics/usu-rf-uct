/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t halfword_alias __attribute__((__may_alias__));

uint32_t rw_le_v9_init_tx_descriptor_old(
    uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3,
    uint32_t a4, uint32_t a5, uint32_t a6, uint32_t a7)
{
    /*
     * On RV32 the CFA is the incoming stack pointer. The original
     * routine reads these stack slots in addition to its register arguments.
     */
    const uintptr_t incoming_sp = (uintptr_t)__builtin_dwarf_cfa();
    const uintptr_t descriptor = (uintptr_t)a1;
    uint32_t first = a2 & UINT32_C(0x7fff);

    if (a0 != 0) {
        first |= ((a3 & 3u) << 16)
               | ((a4 & 1u) << 18)
               | ((a5 & 1u) << 19)
               | ((a6 & 1u) << 20)
               | (a7 << 24);
    } else {
        const uint32_t slot8  = *(const volatile word_alias *)(incoming_sp + 8u);
        const uint32_t slot12 = *(const volatile word_alias *)(incoming_sp + 12u);
        const uint32_t slot4  = *(const volatile word_alias *)(incoming_sp + 4u);
        const uint32_t slot0  = *(const volatile word_alias *)incoming_sp;

        first |= ((slot0 & 15u) << 16)
               | ((slot4 & 1u) << 22)
               | ((slot8 & 1u) << 23)
               | (slot12 << 24);
    }

    volatile word_alias *const second_word =
        (volatile word_alias *)(descriptor + 4u);
    *(volatile word_alias *)descriptor = first;
    *second_word = 0;

    const uint32_t upper = *second_word & UINT32_C(0xffff0000);
    const uint32_t lower =
        *(const volatile halfword_alias *)(incoming_sp + 16u);
    *second_word = upper | lower;

    return a0 != 0 ? UINT32_C(0x00080000) : 0;
}
