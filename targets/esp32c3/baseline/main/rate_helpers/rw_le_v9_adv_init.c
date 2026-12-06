/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);
extern void rw_fill_adv_buf(uint32_t);
extern uint32_t rw_fill_scanrsp_buf(uint32_t);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t rw_le_v9_adv_init(uint32_t value)
{
    WORD_AT(0x60031120u) =
        (WORD_AT(0x60031120u) & 0xffffc000u) | (value & 0x3fffu);
    WORD_AT(0x60031000u) = WORD_AT(0x60031000u) & 0xffffbfffu;

    rw_le_v9_prep_cs(
        0x3fcd0200u, 5u, 1u, 1u, 1u, 0u, 1u, 0u,                 /* a0-a7 */
        0u, 0u, 0u, 0u, 0u, 0u, 1u, 1u,                         /* sp+0..28 */
        0xdeadbeefu, 0xbeefu, 0x8e89bed6u, 0x555555u,
        39u, 10u, 0u, 0u,                                        /* sp+32..60 */
        4u, 0u, 0u, 0u, 0u, 0u, 0u, 0u,                         /* sp+64..92 */
        200u, 1u, 0x3fcd0300u, 5u, 10u, 7u, 0u, 255u,           /* sp+96..124 */
        0u, 0xdeadbeefu, 0xbeefu);                                /* sp+128..136 */

    WORD_AT(0x3fcd0300u) = 0x14400320u;
    WORD_AT(0x3fcd0304u) = 0u;
    WORD_AT(0x3fcd0304u) = (WORD_AT(0x3fcd0304u) & 0xffff0000u) | 0x0340u;

    WORD_AT(0x3fcd0320u) = 0x18440300u;
    WORD_AT(0x3fcd0324u) = 0u;
    WORD_AT(0x3fcd0324u) = (WORD_AT(0x3fcd0324u) & 0xffff0000u) | 0x0440u;

    rw_fill_adv_buf(0x3fcd0340u);
    return rw_fill_scanrsp_buf(0x3fcd0440u);
}
