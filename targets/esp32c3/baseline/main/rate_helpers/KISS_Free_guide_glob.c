/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pAKGuideGlob;
extern void **g_osi_funcs_p;

uint32_t KISS_Free_guide_glob(void)
{
    void *guide = pAKGuideGlob;
    if (guide == 0)
        return 0;

    void *callee = g_osi_funcs_p[44];
    register uintptr_t result __asm__("a0") = (uintptr_t)guide;

    /* Pass the guide in a0 and capture the raw a0 left by the call. */
    __asm__ volatile (
        "jalr ra, 0(%1)"
        : "+r" (result)
        : "r" (callee)
        : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory"
    );

    pAKGuideGlob = 0;
    return (uint32_t)result;
}
