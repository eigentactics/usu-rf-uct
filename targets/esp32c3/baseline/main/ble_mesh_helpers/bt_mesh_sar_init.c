/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t sar_word_t __attribute__((__may_alias__));
typedef uint16_t sar_halfword_t __attribute__((__may_alias__));

extern unsigned char sar_tx[];
extern unsigned char sar_rx[];

void bt_mesh_sar_init(void)
{
    volatile sar_word_t *const tx = (volatile sar_word_t *)sar_tx;
    volatile sar_halfword_t *const rx_low = (volatile sar_halfword_t *)sar_rx;
    volatile unsigned char *const rx_byte2 = sar_rx + 2;

    const uint32_t old_tx = *tx;
    const unsigned char old_rx_byte2 = *rx_byte2;

    *tx = (old_tx & UINT32_C(0xf0000000)) | UINT32_C(0x09217225);
    *rx_low = UINT16_C(0x5123);
    *rx_byte2 = (unsigned char)(old_rx_byte2 & 0xfcu);
}
