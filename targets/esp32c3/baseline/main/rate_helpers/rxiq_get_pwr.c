/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t rxiq_read(uintptr_t address)
{
    return *(volatile const uint32_t *)address;
}

static uint32_t rxiq_sra32(uint32_t value, unsigned shift)
{
    uint32_t sign = 0u - (value >> 31);
    return ((value ^ sign) >> shift) ^ sign;
}

static uint64_t rxiq_square(uint32_t value)
{
    int64_t signed_value = (int32_t)value;
    return (uint64_t)(signed_value * signed_value);
}

/* Capture the raw a0 result and preserve the register values at this call site. */
static uint32_t rxiq_finish_sample(void *target, uint32_t v0, uint32_t v1,
                                   uint32_t v2, uint32_t v3, uint32_t v4)
{
    register uint32_t a0 __asm__("a0") = v0;
    register uint32_t a1 __asm__("a1") = v1;
    register uint32_t a2 __asm__("a2") = v2;
    register uint32_t a3 __asm__("a3") = v3;
    register uint32_t a4 __asm__("a4") = v4;
    register void *a5 __asm__("a5") = target;

    __asm__ volatile (
        "jalr ra, 0(%5)"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3), "+r"(a4), "+r"(a5)
        :
        : "ra", "a6", "a7", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "memory"
    );
    return a0;
}

uint32_t rxiq_get_pwr(void *selector, void *output)
{
    uint32_t n = (uint32_t)(uintptr_t)selector;
    uint32_t mask = (1u << (n & 31u)) & 0xffffu;
    unsigned shift = (n - 2u) & 31u;
    uint64_t accum0 = 0;
    uint64_t accum1 = 0;
    uint32_t result;

    ((void (*)(uint32_t, void *))g_phyFuns[20])(1u, output);
    ((void (*)(uint32_t))g_phyFuns[21])(1u);

    for (unsigned i = 0; i < 32; ++i) {
        ((void (*)(uint32_t, uint32_t))g_phyFuns[65])(1u, mask);

        uint32_t x = rxiq_sra32(rxiq_read(0x60006148u), shift);
        uint32_t w = rxiq_sra32(rxiq_read(0x60006154u), shift);
        uint32_t z = rxiq_sra32(rxiq_read(0x60006150u), shift);
        uint32_t y = rxiq_sra32(rxiq_read(0x6000614cu), shift);

        uint64_t sample0 = rxiq_square(x + w) + rxiq_square(y - z);
        uint64_t sum_square = rxiq_square(z + y);
        uint64_t sample1 = sum_square + rxiq_square(x - w);

        uint32_t old_low1 = (uint32_t)accum1;
        accum0 += sample0;
        accum1 += sample1;
        uint32_t carry1 = (uint32_t)accum1 < old_low1;

        result = rxiq_finish_sample(g_phyFuns[66],
                                    (uint32_t)(sum_square >> 32),
                                    (uint32_t)sample0,
                                    (uint32_t)accum0,
                                    carry1,
                                    (uint32_t)(accum1 >> 32) - carry1);
    }

    volatile alias_u32 *out = (volatile alias_u32 *)output;
    out[2] = (uint32_t)(accum1 >> 5);
    out[0] = (uint32_t)(accum0 >> 5);
    out[1] = rxiq_sra32((uint32_t)(accum0 >> 32), 5);
    out[3] = rxiq_sra32((uint32_t)(accum1 >> 32), 5);

    return result;
}
