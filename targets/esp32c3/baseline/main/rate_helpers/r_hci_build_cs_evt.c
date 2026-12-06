/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_tl_env[];

uint32_t r_hci_build_cs_evt(void *arg)
{
    uint8_t *p = arg;

    p[7] = 0x0f;
    const uint8_t opcode_lo = p[8];
    const uint8_t opcode_hi = p[9];
    p[8] = 4;
    p[9] = p[12];

    const uint8_t credits = hci_tl_env[0x15];
    p[11] = opcode_lo;
    p[10] = (credits & 0x80u) ? 0 : credits;
    p[12] = opcode_hi;

    return (uint32_t)(uintptr_t)(p + 7);
}
