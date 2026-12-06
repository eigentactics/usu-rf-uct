/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t r_llc_start(void *, uint32_t, uint32_t);

uint32_t r_llc_start_eco_hack(void *link, uint32_t arg1, uint32_t arg2)
{
    uintptr_t id = (uintptr_t)link;
    register uintptr_t a0 __asm__("a0") = id;
    register uint32_t a1 __asm__("a1") = arg1;
    register uint32_t a2 __asm__("a2") = arg2;
    unsigned update;

    /*
     * The first call receives the original argument registers. If the
     * second call is taken, it receives those registers as left by the
     * first call, including the first call's result in a0.
     */
    __asm__ volatile (
        "lw a5, 56(%[plf])\n\t"
        "jalr ra, 0(a5)\n\t"
        "lbu a5, 13(a0)\n\t"
        "bgeu %[id], a5, 1f\n\t"
        "la a5, r_ip_funcs_p\n\t"
        "lw a5, 0(a5)\n\t"
        "lui a4, 1\n\t"
        "add a5, a5, a4\n\t"
        "lw a5, -1776(a5)\n\t"
        "jalr ra, 0(a5)\n\t"
        "li %[update], 1\n\t"
        "j 2f\n\t"
        "1: li %[update], 0\n\t"
        "2:\n\t"
        : "+&r"(a0), "+&r"(a1), "+&r"(a2), [update] "=&r"(update)
        : [plf] "r"(r_plf_funcs_p), [id] "r"(id)
        : "ra", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    if (update) {
        volatile uint16_t *first = (volatile uint16_t *)a0;
        volatile uint16_t *second = (volatile uint16_t *)(a0 + 2u);
        uint16_t mask = (uint16_t)~(UINT32_C(1) << (id & 31u));

        *first = (uint16_t)(*first & mask);
        *second = (uint16_t)(*second & mask);
    }

    return r_llc_start(link, arg1, arg2);
}
