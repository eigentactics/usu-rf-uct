/*
 * Reconstructed EFR32xG21 RAIL transmit-power configuration accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

uint32_t sli_rail_cf50ae1dfb8da3eb68d750f23ae5c9ec(void *rail_handle, void *config_out)
{
    const unsigned char *cached_config = (const unsigned char *)rail_handle + 304;
    unsigned char *config = config_out;
    uint32_t word;
    uint16_t ramp_time;

    __builtin_memcpy(&word, cached_config, sizeof(word));
    __builtin_memcpy(config, &word, sizeof(word));
    __builtin_memcpy(&ramp_time, cached_config + sizeof(word), sizeof(ramp_time));
    __builtin_memcpy(config + sizeof(word), &ramp_time, sizeof(ramp_time));
    return 0;
}
