/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX packet information.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t test, uint32_t file, uint32_t line);

uintptr_t sli_rail_052f8b2565813079f19c931bac48db51(uint8_t *handle, uintptr_t packet,
                                                    struct rx_packet_info *information)
{
    uintptr_t base = RX_WORD(handle, 24);
    uint16_t capacity = RX_HALFWORD(handle, 58);
    uint32_t atomic = CORE_EnterCritical();
    uint16_t position = RX_HALFWORD(handle, 60);
    uint32_t mask = capacity - 1u;
    uintptr_t index = base + (position & mask);
    uintptr_t oldest = base + ((position & mask) & ~7u);
    int32_t queued = RX_HALFWORD(handle, 62);
    if (packet == 3) {
        packet = sli_rail_101f4b3f7ec22758e9c3af4867b037bf;
        if (packet) {
            packet &= ~(uintptr_t)1;
        } else {
            packet = base + ((position + queued - 7u) & mask & ~7u);
        }
    } else if (packet == 1 || packet == 2) {
        if (packet == 2) {
            queued -= 8;
        }
        packet = oldest;
    }

    int32_t delta = (int32_t)(packet - index);
    if (delta < 0) {
        delta += capacity;
    }
    if (delta >= queued) {
        CORE_ExitCritical(atomic);
        return 0;
    }
    if (!information) {
        CORE_ExitCritical(atomic);
        return packet;
    }

    uint32_t cursor;
    if (packet == oldest) {
        cursor = RX_WORD(BUFC_BASE, 68);
    } else {
        uintptr_t previous = packet - 8;
        if (previous < base) {
            previous += capacity & ~7u;
        }
        cursor = RX_HALFWORD(previous, 0) & 0x1fffu;
    }

    uint16_t data_size = RX_HALFWORD(handle, 18);
    uint32_t completed = RX_WORD(BUFC_BASE, 136) & 0x1fffu;
    uint32_t data_mask = data_size - 1u;
    uint16_t length;
    if (delta < (int32_t)completed) {
        uint16_t header = RX_HALFWORD(packet, 0);
        if (header >= 0x4000u) {
            CORE_ExitCritical(atomic);
            return 0;
        }
        uint8_t status = RX_BYTE(packet, 2) & 7u;
        information->status = status;
        uint32_t pending = ((header & 0x1fffu) - cursor) & (data_mask | data_size);
        if (status > 5 && RX_WORD(UINT32_C(0xb8004000), 84)) {
            pending -= 8;
        }
        length = (uint16_t)pending;
        sli_rail_205167ae842e22724c3f35c6430eeddb((int16_t)length >= 0, 4, 1089);
        information->length = length;
        information->filter_mask = RX_BYTE(packet, 3);
    } else {
        length = (uint16_t)((RX_WORD(BUFC_BASE, 64) - cursor) & (data_mask | data_size));
        uint32_t state = RX_WORD(RAC_BASE, 12);
        information->status = ((int16_t)length > 0 || ((state >> 24) & 15u) == 3) ? 8 : 0;
        uint32_t filters = RX_WORD(RAC_BASE, 120);
        information->length = length;
        information->filter_mask = (uint8_t)(filters >> 8);
    }

    uintptr_t ring = RX_WORD(handle, 28);
    uint32_t start = data_mask & cursor;
    information->first = (uint8_t *)(ring + start);
    if (start + length > data_size) {
        information->first_length = (uint16_t)(data_size - start);
        information->second = (uint8_t *)ring;
    } else {
        information->first_length = length;
        information->second = 0;
    }
    CORE_ExitCritical(atomic);
    return packet;
}
