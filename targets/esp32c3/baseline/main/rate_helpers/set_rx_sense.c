/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

static inline uint32_t update_register(uintptr_t address, uint32_t keep,
                                       uint32_t bits)
{
    volatile uint32_t *reg = (volatile uint32_t *)address;
    uint32_t value = (*reg & keep) | bits;
    *reg = value;
    return value;
}

static uint32_t set_rx_sense_body(uint32_t input, uint32_t noise)
    __asm__("set_rx_sense_body") __attribute__((used, noinline));

static uint32_t set_rx_sense_body(uint32_t input, uint32_t noise)
{
    const int32_t half_noise = (int32_t)(noise + 1u) / 2;
    const uint32_t sense = ((input << 1) - (uint32_t)half_noise) & 0xffffu;
    const int32_t signed_sense =
        (int32_t)(sense ^ 0x8000u) - 0x8000;
    const uint32_t level = ((input + 256u) << 2) & 0xffffu;
    const int enabled = input != 0;
    const int high_level = enabled && level > 680u;

    update_register((PHY_AGC_BASE + 0x1cu), 0xff00ffffu,
                    enabled && signed_sense > 32 ? 0x00010000u : 0x00200000u);
    update_register((PHY_AGC_BASE + 0x10u), 0x007fffffu,
                    enabled && signed_sense > 12 ? sense << 23 : 0x06000000u);
    update_register((PHY_AGC_BASE + 0x14u), 0x007fffffu,
                    enabled && signed_sense > 2 ? sense << 23 : 0x01000000u);

    update_register((PHY_AGC_BASE + 0xccu), 0xfffffc00u,
                    high_level ? level & 0x3fcu : 680u);
    update_register((PHY_AGC_BASE + 0xccu), 0xfff003ffu,
                    enabled && level > 654u
                        ? (level << 10) & 0x000ff000u : 0x000a3800u);
    update_register((PHY_AGC_BASE + 0xccu), 0xc00fffffu,
                    high_level ? (level << 20) & 0x3ff00000u : 0x2a800000u);

    update_register((PHY_AGC_BASE + 0x44u), 0xffffff00u,
                    enabled && signed_sense >= -1 ? sense & 0xffu : 254u);

    if (enabled && signed_sense > 32)
        return update_register((PHY_AGC_BASE + 0x124u), 0xff00ffffu,
                               (sense << 16) & 0x00ff0000u);

    update_register((PHY_AGC_BASE + 0x124u), 0xff00ffffu, 0x00200000u);
    return sense;
}

/* Retail takes the sense input in a0 (`mv s0,a0`, then the full 32-bit value:
   `bnez s0`, `slli a0,s0,1`, `addi a5,s0,256`), as its callers declare it
   (reset_cs_thres, update_cs_thres: void set_rx_sense(int32_t)). The naked
   wrapper keeps the incoming a0 across read_hw_noisefloor and passes it to the
   body as `input`; a naked function cannot name its parameter in C, so the asm
   reads it from a0 directly. */
__attribute__((naked)) uint32_t set_rx_sense(int32_t input __attribute__((unused)))
{
    __asm__(
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "sw a0, 8(sp)\n\t"
        "call read_hw_noisefloor\n\t"
        "mv a1, a0\n\t"
        "lw a0, 8(sp)\n\t"
        "lw ra, 12(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "tail set_rx_sense_body\n\t"
    );
}
