/*
 * Reconstructed EFR32xG21 RAIL split RX packet copy.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern void *fifo_memcpy(void *destination, const void *source, size_t count) __asm__("memcpy");

uint32_t sl_rail_copy_rx_packet(void *handle, uint8_t *destination, const struct rx_packet_info *packet)
{
    (void)handle;
    const uint8_t *first = packet->first;
    uint16_t first_length = packet->first_length;
    uint8_t *start = fifo_memcpy(destination, first, first_length);
    const uint8_t *second = packet->second;
    if (second) {
        first_length = packet->first_length;
        uint16_t length = packet->length;
        fifo_memcpy(start + first_length, second, (uint16_t)(length - first_length));
    }
    return 0;
}
