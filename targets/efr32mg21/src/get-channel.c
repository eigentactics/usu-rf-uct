/*
 * Reconstructed EFR32xG21 RAIL current-channel accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

enum {
    CHANNEL_OFFSET = 46,
    CHANNEL_STATE_OFFSET = 224,
    STATUS_OK = 0,
    STATUS_INVALID_CALL = 14,
};

uint32_t sl_rail_get_channel(void *rail_handle, uint16_t *channel)
{
    const unsigned char *handle = rail_handle;
    uint32_t channel_state;
    __builtin_memcpy(&channel_state, handle + CHANNEL_STATE_OFFSET, sizeof(channel_state));
    if (channel_state == 0) {
        return STATUS_INVALID_CALL;
    }

    uint16_t current_channel;
    __builtin_memcpy(&current_channel, handle + CHANNEL_OFFSET, sizeof(current_channel));
    *channel = current_channel;
    return current_channel == UINT16_MAX ? STATUS_INVALID_CALL : STATUS_OK;
}

extern __typeof__(sl_rail_get_channel) RAIL_GetChannel
    __attribute__((alias("sl_rail_get_channel")));
