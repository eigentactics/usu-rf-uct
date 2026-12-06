/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pAkTrans;
extern void **g_osi_funcs_p;

uint32_t KISS_Free_Glob_Trans(void)
{
    void *trans = pAkTrans;
    if (trans == 0)
        return 0;

    void *callback = g_osi_funcs_p[44];
    register uintptr_t a0 __asm__("a0") = (uintptr_t)trans;

    /* Preserve the callback's outgoing a0 without assuming a C return type. */
    __asm__ volatile (
        "jalr ra, 0(%[callback])"
        : "+r"(a0)
        : [callback] "r"(callback)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    pAkTrans = 0;
    return (uint32_t)a0;
}
