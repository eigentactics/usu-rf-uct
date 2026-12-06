/*
 * Reconstructed EFR32xG21 RAIL radio RX frame time adjustment.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct rx_frame_time {
    uint32_t time;
    uint16_t length;
    uint8_t position;
};

extern uint32_t sli_rail_83a3874c81bc5511d0e4d7f8af307385(const volatile uint8_t *radio,
                                                        volatile struct rx_frame_time *frame);

uint32_t sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411(const volatile uint8_t *radio,
                                                     volatile struct rx_frame_time *frame)
{
    const uint32_t length = frame->length;
    const uint32_t rate = sli_rail_83a3874c81bc5511d0e4d7f8af307385(radio, frame);
    const uint32_t mode = radio[39];
    const uint32_t bits = 8u * length + (mode == 5u || mode == 6u ? 3u : 0u);
    if (!rate || bits > 65536u) {
        return 2;
    }
    const uint32_t divisor = rate >> 4;
    const uint32_t ticks = divisor ? (62500u * bits + (rate >> 5)) / divisor : 0;
    frame->time = frame->time - ticks;
    frame->position = 5;
    return 0;
}
