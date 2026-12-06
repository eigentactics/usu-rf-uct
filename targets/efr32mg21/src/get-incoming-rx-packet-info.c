/*
 * Reconstructed EFR32xG21 RAIL incoming RX packet information dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_1f9411ee6496fcdb8c7503df81a89421(void *information);

uint32_t sl_rail_get_rx_incoming_packet_info(void *handle, void *information)
{
    (void)handle;
    return sli_rail_1f9411ee6496fcdb8c7503df81a89421(information);
}

extern __typeof__(sl_rail_get_rx_incoming_packet_info) RAIL_GetRxIncomingPacketInfo __attribute__((alias("sl_rail_get_rx_incoming_packet_info")));
