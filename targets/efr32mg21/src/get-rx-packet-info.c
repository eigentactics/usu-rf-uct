/*
 * Reconstructed EFR32xG21 RAIL RX packet information dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const void * sli_rail_052f8b2565813079f19c931bac48db51(void *handle, const void *packet, void *information);

const void * sl_rail_get_rx_packet_info(void *handle, const void *packet, void *information)
{
    return sli_rail_052f8b2565813079f19c931bac48db51(handle, packet, information);
}

extern __typeof__(sl_rail_get_rx_packet_info) RAIL_GetRxPacketInfo __attribute__((alias("sl_rail_get_rx_packet_info")));
