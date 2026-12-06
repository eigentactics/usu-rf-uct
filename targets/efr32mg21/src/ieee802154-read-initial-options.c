/*
 * Reconstructed EFR32xG21 RAIL IEEE 802.15.4 initialization option extraction.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5(void *handle, uint32_t first, uint32_t second,
                                                        uint32_t third, uint8_t frame_mask);

uint32_t sli_rail_a77723a7d20772fe7f5c5bac377eb770(void *handle, const volatile uint8_t *config)
{
    uint8_t frame_mask = config[40];
    uint8_t third = config[43];
    uint8_t second = config[41];
    uint8_t first = config[42];
    return sli_rail_98bbf79a9d5372aef3bfc63b8029e5b5(handle, first, second, third, frame_mask);
}
