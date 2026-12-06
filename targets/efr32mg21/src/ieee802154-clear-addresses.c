/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 address filter reset.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern const uint8_t sli_rail_78ce8b40f7196493de99e0d9ea79b6c4[];
extern uint32_t sli_rail_7f52347882ddbba7a077ea8579225490(void *handle, uint16_t pan, uint8_t index);
extern uint32_t sli_rail_0bdeace83920f49d6521258171637f3c(void *handle, uint16_t address, uint8_t index);
extern uint32_t sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(void *handle, const uint8_t *address, uint8_t index);

uint32_t sli_rail_bd523e50f8dd0476bd448bb4ab0a0bba(void *handle)
{
    uint32_t status = sli_rail_7f52347882ddbba7a077ea8579225490(handle, UINT16_MAX, UINT8_MAX);
    if (status) {
        return status;
    }
    status = sli_rail_0bdeace83920f49d6521258171637f3c(handle, UINT16_MAX, UINT8_MAX);
    if (status) {
        return status;
    }
    return sli_rail_3ec854c4301ae6ed04c0338b9dec6a8d(handle, sli_rail_78ce8b40f7196493de99e0d9ea79b6c4, UINT8_MAX);
}
