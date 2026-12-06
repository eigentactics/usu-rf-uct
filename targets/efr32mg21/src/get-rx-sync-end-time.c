/*
 * Reconstructed EFR32xG21 RAIL RX sync-word end timestamp dispatch.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411(void *handle, void *details);

uint32_t sl_rail_get_rx_time_sync_word_end(void *handle, void *details)
{
    return sli_rail_7c201d3a9ca88f5ac3f4c5533bfc9411(handle, details);
}
