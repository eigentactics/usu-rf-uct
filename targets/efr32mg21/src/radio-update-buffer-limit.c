/*
 * Reconstructed EFR32xG21 RAIL buffer controller FIFO limit update.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern void sli_rail_d098fb7ee08dc8d454a1df118de69bc4(void *destination, const void *source, uint32_t limit);

void sli_rail_53ead1b019a1cdfd0829dbc64825eeac(const void *payload, uint32_t limit, uint32_t finalize)
{
    if (payload) {
        REG32(0x540040c0) = 1;
        sli_rail_d098fb7ee08dc8d454a1df118de69bc4((void *)UINT32_C(0x54004098), payload, limit);
    } else if (limit) {
        if (REG32(0x540040a4) > limit) {
            REG32(0x540040c0) = 1;
        }
        REG32(0x540040a0) = limit;
        REG32(0x540040c0) = 2;
    } else {
        REG32(0x540040c0) = 1;
    }
    if (finalize) {
        REG32(0x540040c0) = 4;
    }
}
