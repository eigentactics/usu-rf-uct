/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

typedef uint32_t pm_alias_u32 __attribute__((__may_alias__));

static inline uint32_t pm_load_word(unsigned offset)
{
    return *(const volatile pm_alias_u32 *)((const uint8_t *)&g_pm + offset);
}

uint32_t pm_is_in_wifi_slice_threshold(uint32_t low, uint32_t high,
                                      uint32_t threshold)
{
    void *entry = g_osi_funcs_p[100];
#ifndef __riscv
    uint32_t r0  = low;
    uint32_t r1  = high;
    uint32_t r2  = threshold;
#else /* __riscv */
    register uint32_t r0 __asm__("a0") = low;
    register uint32_t r1 __asm__("a1") = high;
    register uint32_t r2 __asm__("a2") = threshold;
#endif /* __riscv */

    /* Forward the incoming argument registers without assuming a C prototype. */
#ifndef __riscv
    r0 = ((uint32_t (*)(uint32_t, uint32_t, uint32_t))entry)(r0, r1, r2);
#else /* __riscv */
    __asm__ volatile (
        "jalr ra, 0(%[entry])"
        : "+r"(r0), "+r"(r1), "+r"(r2)
        : [entry] "r"(entry)
        : "ra", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
#endif /* __riscv */

    if (r0 == 0)
        return 1;

    uint32_t end_low =
        pm_load_word(offsetof(struct pm, coex_slice_deadline));
    uint32_t end_high =
        pm_load_word(offsetof(struct pm, coex_slice_deadline) + 4);

    if (high > end_high || (high == end_high && low >= end_low))
        return 0;

    uint32_t delta_low = end_low - low;
    uint32_t delta_high = end_high - high - (end_low < low);
    if (delta_high == 0 && delta_low < threshold)
        return 0;

    if (*(const volatile uint8_t *)((const uint8_t *)&g_pm +
                                    offsetof(struct pm, reserved_21f)) == 0)
        return 1;

    end_low = pm_load_word(offsetof(struct pm, reserved_238));
    end_high = pm_load_word(offsetof(struct pm, reserved_238) + 4);

    /* This comparison uses only the low word of the input timestamp. */
    if (end_high == 0 && low >= end_low)
        return 0;

    delta_low = end_low - low;
    delta_high = end_high - (end_low < low);
    return delta_high != 0 || delta_low >= threshold;
}
