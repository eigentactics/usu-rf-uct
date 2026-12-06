/*
 * Reconstructed EFR32xG21 RAIL RX packet details dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_e331ba91c2ae1705d8ddbb0caff1d0a5(void *handle, const void *packet, void *details);

uint32_t sl_rail_get_rx_packet_details(void *handle, const void *packet, void *details)
{
    return sli_rail_e331ba91c2ae1705d8ddbb0caff1d0a5(handle, packet, details);
}

extern __typeof__(sl_rail_get_rx_packet_details) RAIL_GetRxPacketDetailsAlt __attribute__((alias("sl_rail_get_rx_packet_details")));
