/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t DebugE256PublicKey_x[];
extern uint8_t DebugE256PublicKey_y[];
extern uint8_t DebugE256SecretKey[];

uint32_t r_ecc_get_debug_Keys(uint32_t secret_addr, uint32_t x_addr,
                             uint32_t y_addr)
{
    unsigned char *secret = (unsigned char *)(uintptr_t)secret_addr;
    unsigned char *x = (unsigned char *)(uintptr_t)x_addr;
    unsigned char *y = (unsigned char *)(uintptr_t)y_addr;

    for (int i = 31; i >= 0; --i) {
        x[i] = DebugE256PublicKey_x[i];
        y[i] = DebugE256PublicKey_y[i];
        secret[i] = DebugE256SecretKey[i];
    }

    return secret_addr;
}
