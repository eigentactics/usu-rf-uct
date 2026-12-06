/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 optional packet notification.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef void (*packet_callback_t)(void *handle, uint32_t status);
extern packet_callback_t volatile sli_rail_416b8bd069a196e46ab21a61f0b8399d;

void sli_rail_e5d70455f7278c7165877ad98724511c(void *handle, uint32_t status)
{
    packet_callback_t callback = sli_rail_416b8bd069a196e46ab21a61f0b8399d;
    if (callback) {
        callback(handle, status);
    }
}
