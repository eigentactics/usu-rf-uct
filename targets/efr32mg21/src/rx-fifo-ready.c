/*
 * Reconstructed EFR32xG21 RAIL radio FIFO readiness.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint16_t fifo_size_t __attribute__((may_alias));

uint32_t sli_rail_f66fab2bd9ca95e764ec1163bf5d8b5d(const uint8_t *handle)
{
    const volatile fifo_size_t *sizes = (const volatile fifo_size_t *)(handle + 16);
    return sizes[1] && sizes[0];
}
