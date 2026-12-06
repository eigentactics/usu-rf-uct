/*
 * Reconstructed EFR32xG21 RAIL buffer controller live RX packet information.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

uint32_t sli_rail_1f9411ee6496fcdb8c7503df81a89421(struct rx_packet_info *information)
{
    const uint8_t *handle = RAIL_ActiveHandle;
    uint16_t size = RX_HALFWORD(handle, 18);
    uint16_t position = (uint16_t)RX_WORD(BUFC_BASE, 72);
    uint32_t end = RX_WORD(BUFC_BASE, 64);
    uint16_t mask = (uint16_t)(size - 1u);
    uint32_t length = (end - position) & (mask | size);
    information->status = length ? 8 : 0;
    uint32_t filters = RX_WORD(RAC_BASE, 120);
    information->length = (uint16_t)length;
    information->filter_mask = (uint8_t)(filters >> 8);
    uintptr_t ring = RX_WORD(handle, 28);
    uint32_t start = position & mask;
    information->first = (uint8_t *)(ring + start);
    if (start + length > size) {
        information->first_length = (uint16_t)(size - start);
        information->second = (uint8_t *)ring;
    } else {
        information->first_length = (uint16_t)length;
        information->second = 0;
    }
    return 0;
}
