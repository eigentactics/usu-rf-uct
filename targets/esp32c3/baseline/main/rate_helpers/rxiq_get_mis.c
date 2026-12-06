/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

extern int64_t __divdi3(int64_t, int64_t);

static uint32_t rv32_sra(uint32_t value, uint32_t count)
{
    count &= 31u;
    if (value & UINT32_C(0x80000000))
        return ~((~value) >> count);
    return value >> count;
}

static uint64_t rv32_signed_product(uint32_t lhs, uint32_t rhs)
{
    return (uint64_t)((int64_t)(int32_t)lhs * (int64_t)(int32_t)rhs);
}

static int round_low_byte(int64_t quotient)
{
    uint32_t byte = (uint32_t)quotient & 0xffu;
    int value = (int)byte - ((byte & 0x80u) ? 256 : 0);
    return (value + 1) >> 1;
}

uint32_t rxiq_get_mis(uint32_t scale, uint32_t output_addr, uint32_t verbose)
{
    uint32_t r148 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x148u);
    uint32_t r154 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x154u);
    uint32_t r150 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x150u);
    uint32_t r14c = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x14cu);

    uint32_t shift = scale - 2u;
    r148 = rv32_sra(r148, shift);
    r154 = rv32_sra(r154, shift);
    r150 = rv32_sra(r150, shift);
    r14c = rv32_sra(r14c, shift);

    uint32_t x = r148 + r154;
    uint32_t y = r14c - r150;
    uint32_t u = r148 - r154;
    uint32_t v = r150 + r14c;

    uint64_t denominator = rv32_signed_product(x, x)
                         + rv32_signed_product(y, y);
    uint64_t numerator0 = rv32_signed_product(x, u)
                        - rv32_signed_product(y, v);
    uint64_t numerator1 = rv32_signed_product(x, v)
                        + rv32_signed_product(y, u);

    if (denominator == 0)
        denominator = 1;

    int64_t q0 = __divdi3((int64_t)(numerator0 << 9), (int64_t)denominator);
    int64_t q1 = __divdi3((int64_t)(numerator1 << 9), (int64_t)denominator);

    int m0 = round_low_byte(q0);
    int m1 = round_low_byte(q1);
    volatile uint8_t *out = (volatile uint8_t *)(uintptr_t)output_addr;
    out[0] = (uint8_t)m0;
    out[1] = (uint8_t)m1;

    if (verbose) {
        uint32_t r164 = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x164u);
        int32_t level = (int32_t)rv32_sra(r164, scale - 3u);
        return (uint32_t)phy_printf("%d, %d-%d, ", (int)level, m0, m1);
    }

    return (uint32_t)q1;
}
