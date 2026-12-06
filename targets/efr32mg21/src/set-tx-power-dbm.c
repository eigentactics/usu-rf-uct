/*
 * Reconstructed EFR32xG21 RAIL transmit-power request.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t (*power_callback_t)(void *handle, int16_t power, uint32_t option, void *output);

extern uint16_t sli_rail_32b947d0db0ccb02d30ae600977c0235(void);
extern uint32_t sli_rail_446e19876e72ca2b74e31c09b94a4eea(uint16_t millivolts);
extern uint32_t sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82(void *handle, int16_t power,
                                                       uint32_t option, void *output);

uint32_t RAIL_SetTxPowerDbm(void *handle, int16_t power)
{
    uint16_t millivolts = sli_rail_32b947d0db0ccb02d30ae600977c0235();
    sli_rail_446e19876e72ca2b74e31c09b94a4eea(millivolts);
    power_callback_t callback;
    __builtin_memcpy(&callback, (const unsigned char *)handle + 240, sizeof(callback));
    if (callback) {
        return callback(handle, power, 0, 0);
    }
    sli_rail_984b4b7d4bcd6e72d28d953fbc3f5c82(handle, power, 1, 0);
    return 0;
}
