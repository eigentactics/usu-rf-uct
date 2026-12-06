/*
 * Reconstructed EFR32xG21 RAIL symbol-rate accessor.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stddef.h>
#include <stdint.h>

enum {
    RATE_CONFIG_OFFSET = 228,
    RATE_NUMERATOR_OFFSET = 32,
    RATE_DIVISOR_OFFSET = 37,
};

extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t condition,
                                                     uint32_t file_id, uint32_t line);

uint32_t sli_rail_abc7196ead04976a18289a1791500047(void *rail_handle)
{
    const unsigned char *handle = rail_handle;
    const unsigned char *config;
    __builtin_memcpy(&config, handle + RATE_CONFIG_OFFSET, sizeof(config));
    if (config != NULL) {
        uint32_t header;
        __builtin_memcpy(&header, config, sizeof(header));
        if (header > 2) {
            uint32_t divisor = config[RATE_DIVISOR_OFFSET];
            if (divisor == 0) {
                return 0;
            }
            uint32_t numerator;
            __builtin_memcpy(&numerator, config + RATE_NUMERATOR_OFFSET, sizeof(numerator));
            return numerator / divisor;
        }
    }
    sli_rail_205167ae842e22724c3f35c6430eeddb(0, 76, 3168);
    return 0;
}
