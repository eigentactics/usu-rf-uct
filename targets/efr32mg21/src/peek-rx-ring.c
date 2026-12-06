/*
 * Reconstructed EFR32xG21 RAIL buffer controller RX ring peek.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include "rx-fifo.h"

extern void sli_rail_33d661e401ffa5b40584048fe4dff1c2(uintptr_t fifo, uint8_t *destination,
                                                      uint32_t length, uint32_t offset, uint8_t consume);

uint32_t sli_rail_cf127192a488f2899b98e74293e0d50f(uintptr_t fifo, uint8_t *destination,
                                                    uint32_t length, uint32_t offset)
{
    sli_rail_33d661e401ffa5b40584048fe4dff1c2(fifo, destination, length, offset, 0);
    return length;
}
