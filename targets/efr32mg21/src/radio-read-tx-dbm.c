/*
 * Reconstructed EFR32xG21 RAIL transmit power conversion.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t RAIL_GetTxPowerConfig(void *handle, void *configuration);
extern uint8_t sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369(void *handle);
extern int16_t RAIL_ConvertRawToDbm(void *handle, uint8_t mode, uint8_t level);

int16_t RAIL_GetTxPowerDbm(void *handle)
{
    _Alignas(uint32_t) uint8_t configuration[8];
    RAIL_GetTxPowerConfig(handle, configuration);
    const uint8_t level = sli_rail_d3fbd68f6cc2bb245c4d9a2b7306a369(handle);
    if (level == UINT8_MAX) {
        return INT16_MIN;
    }
    return RAIL_ConvertRawToDbm(handle, configuration[0], level);
}
