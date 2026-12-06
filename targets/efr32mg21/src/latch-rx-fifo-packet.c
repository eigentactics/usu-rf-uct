/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX packet latch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

uint32_t sli_rail_0906929bba6a17fd8a9605e65064a9f4(void)
{
    uint8_t *handle = RAIL_ActiveHandle;
    uint16_t queued = RX_HALFWORD(handle, 62);
    uint16_t position = RX_HALFWORD(handle, 60);
    uint32_t mask = RX_HALFWORD(handle, 58) - 1u;
    uintptr_t base = RX_WORD(handle, 24);
    uintptr_t slot = base + (((position + queued - 7u) & mask) & ~7u);
    uint16_t next = (uint16_t)(queued + 8u);
    RX_HALFWORD(handle, 62) = next;
    RX_WORD(BUFC_BASE, 140) = next;
    RX_WORD(BUFC_CLEAR, 224) = UINT32_C(0x40000);
    RX_WORD(NVIC, 388) = 1;
    uint32_t status = RX_BYTE(slot, 2) & 7u;
    if (status == 4) {
        while (RX_WORD(RAC_BASE, 12) & UINT32_C(0x80000)) {
        }
    }
    sli_rail_101f4b3f7ec22758e9c3af4867b037bf = slot;
    return status;
}
