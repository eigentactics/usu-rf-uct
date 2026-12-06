/*
 * Reconstructed EFR32xG21 RAIL buffer controller pending RX state service.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

void sli_rail_893fd72dfcf6ebbe2598a01d375fa2c0(void)
{
    const uint32_t pending = UINT32_C(0x10000);
    if (RX_WORD(BUFC_BASE, 224) & pending) {
        RX_WORD(BUFC_CLEAR, 224) = pending;
        RX_WORD(BUFC_SET, 236) = pending;
        uint32_t position = RX_WORD(BUFC_BASE, 64);
        RX_WORD(BUFC_BASE, 128) = position & 0xffu;
        RX_WORD(BUFC_BASE, 128) = (position >> 8) & 0xffu;
        RX_WORD(BUFC_BASE, 128) = 4;
        for (unsigned i = 0; i < 5; ++i) {
            RX_WORD(BUFC_BASE, 128) = 0;
        }
    }
}
