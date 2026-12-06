/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t sch_alarm_env[];

typedef uint32_t alarm_word __attribute__((__may_alias__));

uint32_t r_sch_alarm_set(uint32_t alarm)
{
    const uint32_t mask = UINT32_C(0x0fffffff);
    const uint32_t limit = UINT32_C(0x07fffffe);
    uint32_t clock;
    uint32_t phase;

    /* Keep the callback's two RV32 result registers without assuming a C type. */
    {
        register uint32_t a0 __asm__("a0") = alarm;
        register uint32_t a1 __asm__("a1");

        __asm__ volatile (
            "lw a5, 0(%[osi])\n\t"
            "lw a5, 20(a5)\n\t"
            "jalr a5\n\t"
            "lw a5, 0(%[modules])\n\t"
            "lw a5, 708(a5)\n\t"
            "jalr a5"
            : "+&r"(a0), "=&r"(a1)
            : [osi] "r"(&r_osi_funcs_p),
              [modules] "r"(&r_modules_funcs_p)
            : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
              "a2", "a3", "a4", "a5", "a6", "a7", "memory"
        );

        clock = a0;
        phase = a1;
    }

    volatile alarm_word *node = (volatile alarm_word *)(uintptr_t)alarm;
    uint32_t earliest = (clock + (624u - phase > 500u ? 1u : 2u)) & mask;

    if (((node[1] - earliest) & mask) > limit)
        node[1] = earliest;

    uint32_t prev = 0;
    uint32_t cur = *(volatile alarm_word *)(void *)sch_alarm_env;

    while (cur != 0) {
        volatile alarm_word *entry = (volatile alarm_word *)(uintptr_t)cur;
        uint32_t entry_time = entry[1];
        uint32_t alarm_time = node[1];

        if (((entry_time - alarm_time) & mask) <= limit)
            break;

        prev = cur;
        cur = entry[0];
    }

    /* Pass a0 through the final callback chain and return its final value. */
    register uintptr_t a0 __asm__("a0") = (uintptr_t)sch_alarm_env;
    register uint32_t a1 __asm__("a1") = prev;
    register uint32_t a2 __asm__("a2") = alarm;

    __asm__ volatile (
        "lw a5, 0(%[modules])\n\t"
        "beqz a1, 1f\n\t"
        "lw a5, 48(a5)\n\t"
        "jalr a5\n\t"
        "j 2f\n"
        "1:\n\t"
        "lw a5, 76(a5)\n\t"
        "mv a1, a2\n\t"
        "jalr a5\n\t"
        "lw a5, 0(%[ip])\n\t"
        "lw a5, 1800(a5)\n\t"
        "jalr a5\n"
        "2:\n\t"
        "lw a5, 0(%[osi])\n\t"
        "lw a5, 24(a5)\n\t"
        "jalr a5"
        : "+&r"(a0), "+&r"(a1), "+&r"(a2)
        : [modules] "r"(&r_modules_funcs_p),
          [ip] "r"(&r_ip_funcs_p),
          [osi] "r"(&r_osi_funcs_p)
        : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "a3", "a4", "a5", "a6", "a7", "memory"
    );

    return (uint32_t)a0;
}
