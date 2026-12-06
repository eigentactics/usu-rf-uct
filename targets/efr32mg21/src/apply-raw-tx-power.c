/*
 * Reconstructed EFR32xG21 RAIL raw transmit-power update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern volatile uint32_t sli_rail_fe6dadac3f4db73f5693b947d395ca72;
extern uint8_t sli_rail_f39e32907732bd5a8a1ddb0f9d681d93(uint8_t mode);
extern uint8_t sli_rail_1040bf941e847cb582a86b6ad519d354(uint8_t mode);
extern uint8_t sli_rail_08c8419aa71adfff4194c3a91186dc0b(uint8_t level);
extern void sli_rail_0253fd9ac1e21acdc9ffa6ba468555a5(void *handle);

uint32_t sli_rail_cd62b828417e3475c6b58e9a311685cc(void *handle, uint8_t level, uint32_t defer)
{
    enum { PA_UNCONFIGURED = 12, INVALID_STATE = 2, INVALID_POWER = 33 };
    volatile uint8_t *cached = handle;
    uint8_t mode = cached[304];
    if (mode == PA_UNCONFIGURED) {
        return INVALID_STATE;
    }
    if (level == UINT8_MAX) {
        return INVALID_POWER;
    }
    if (defer) {
        sli_rail_fe6dadac3f4db73f5693b947d395ca72 = UINT32_MAX;
    }
    uint8_t minimum = sli_rail_f39e32907732bd5a8a1ddb0f9d681d93(mode);
    uint8_t maximum = sli_rail_1040bf941e847cb582a86b6ad519d354(cached[304]);
    if (level > maximum) {
        level = maximum;
    }
    if (level < minimum) {
        level = minimum;
    }
    cached[43] = level;
    uint32_t status = sli_rail_08c8419aa71adfff4194c3a91186dc0b(level) == UINT8_MAX ? INVALID_POWER : 0;
    if (!defer) {
        sli_rail_0253fd9ac1e21acdc9ffa6ba468555a5(handle);
    }
    return status;
}
