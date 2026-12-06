/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX packet release.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);
extern void sli_rail_893fd72dfcf6ebbe2598a01d375fa2c0(void);
extern void sli_rail_1161b5fbd248b16b9006cacb961f2bf2(uint8_t *state, uint32_t configuration);

uint32_t sli_rail_f921a6fdde390c986016ab0c8bf49fae(uint8_t *handle, uintptr_t packet)
{
    if (!packet) {
        return 14;
    }
    uintptr_t base = RX_WORD(handle, 24);
    uint16_t capacity = RX_HALFWORD(handle, 58);
    uint32_t atomic = CORE_EnterCritical();
    uint16_t position = RX_HALFWORD(handle, 60);
    uint32_t mask = capacity - 1u;
    uintptr_t index = base + (position & mask);
    uintptr_t oldest = base + ((position & mask) & ~7u);
    if (packet == 3) {
        packet = sli_rail_101f4b3f7ec22758e9c3af4867b037bf;
        if (!packet) {
            CORE_ExitCritical(atomic);
            return 14;
        }
        packet &= ~(uintptr_t)1;
    } else if (packet <= 2) {
        packet = oldest;
    }

    uintptr_t latched = sli_rail_101f4b3f7ec22758e9c3af4867b037bf & ~(uintptr_t)1;
    if (latched == packet) {
        sli_rail_101f4b3f7ec22758e9c3af4867b037bf = 0;
    } else {
        int32_t queued = RX_HALFWORD(handle, 62);
        int32_t delta = (int32_t)(packet - index);
        if (delta < 0) {
            delta += capacity;
        }
        if (queued - 8 <= delta) {
            CORE_ExitCritical(atomic);
            return 14;
        }
    }

    uint16_t marked = RX_HALFWORD(packet, 0) | UINT16_C(0x8000);
    RX_HALFWORD(packet, 0) = marked;
    if (packet == oldest) {
        uint16_t queued = RX_HALFWORD(handle, 62);
        uint16_t remaining = queued;
        uintptr_t end = base + capacity;
        uintptr_t next;
        for (;;) {
            remaining = (uint16_t)(remaining - 8u);
            next = oldest + 8;
            if (next >= end) {
                next = base;
            }
            if (remaining <= 8 || RX_HALFWORD(next, 0) < 0x4000u) {
                break;
            }
            oldest = next;
        }
        position = (uint16_t)((position + queued - remaining) & (capacity | mask));
        RX_HALFWORD(handle, 60) = position;
        RX_HALFWORD(handle, 62) = remaining;
        uint16_t next_header = RX_HALFWORD(oldest, 0);
        uint8_t status = RX_BYTE(oldest, 2);
        RX_WORD(BUFC_BASE, 68) = next_header & 0x1fffu;
        RX_WORD(BUFC_BASE, 116) = position;
        RX_WORD(BUFC_BASE, 140) = remaining;
        RX_WORD(BUFC_CLEAR, 224) = UINT32_C(0x40000);
        RX_WORD(NVIC, 388) = 1;
        sli_rail_893fd72dfcf6ebbe2598a01d375fa2c0();
        if ((status & 7u) == 4) {
            (void)RX_WORD(RAC_BASE, 112);
            RX_WORD(RAC_CLEAR, 112) = UINT32_C(0x400000);
            uint32_t configuration = RX_WORD(handle, 148);
            sli_rail_1161b5fbd248b16b9006cacb961f2bf2(handle + 248, configuration);
        }
    }
    CORE_ExitCritical(atomic);
    return 0;
}
