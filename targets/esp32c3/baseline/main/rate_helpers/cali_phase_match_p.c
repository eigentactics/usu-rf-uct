/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

/* The original returns the raw a0 left by the delay call on success. */
static inline uint32_t phase_match_delay(void)
{
    register uint32_t a0 __asm__("a0") = 1u;

    __asm__ volatile (
        "call ets_delay_us"
        : "+r"(a0)
        :
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return a0;
}

uint32_t cali_phase_match_p(void)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x600310f8);

    for (uint32_t group = 0; group < 4u; ++group) {
        for (uint32_t phase = 0; phase < 4u; ++phase) {
            *reg = *reg & ~UINT32_C(0x001);
            *reg = (*reg & ~UINT32_C(0x700)) | (group << 8);
            *reg = (*reg & ~UINT32_C(0x070)) | (phase << 4);
            *reg = *reg | UINT32_C(0x001);

            uint32_t delay_a0 = phase_match_delay();
            if ((*reg & UINT32_C(0x1000)) != 0u)
                return delay_a0;
        }
    }

    return (uint32_t)phy_printf("phase match cali failed!\n");
}
