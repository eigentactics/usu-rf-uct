/*
 * Reconstructed EFR32xG21 RAIL channel-config accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct channel_config;

uint16_t sl_rail_get_first_channel(void *rail_handle,
                                  const struct channel_config *config)
{
    if (config == 0) {
        const unsigned char *handle = rail_handle;
        __builtin_memcpy(&config, handle + 220, sizeof(config));
    }
    if (config == 0) {
        return UINT16_MAX;
    }

    const unsigned char *fields = (const unsigned char *)config;
    uint32_t number_of_entries;
    __builtin_memcpy(&number_of_entries, fields + 12, sizeof(number_of_entries));
    if (number_of_entries == 0) {
        return UINT16_MAX;
    }

    const unsigned char *first_entry;
    __builtin_memcpy(&first_entry, fields + 8, sizeof(first_entry));
    uint16_t first_channel;
    __builtin_memcpy(&first_channel, first_entry + 14, sizeof(first_channel));
    return first_channel;
}
