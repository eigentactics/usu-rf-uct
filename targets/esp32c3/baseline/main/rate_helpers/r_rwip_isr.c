/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t rwip_env[];

typedef uint16_t __attribute__((__may_alias__)) rwip_halfword_t;

/* The original leaves a0 live across each callback. Capture its register
   value without assuming that the callback has a C return value. */
static inline uint32_t rwip_call(void *target, uint32_t value)
{
    register uint32_t a0 __asm__("a0") = value;

    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r" (a0)
        : [target] "r" (target)
        : "ra", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}

uint32_t r_rwip_isr(uint32_t status)
{
    volatile uint32_t *const ack = (volatile uint32_t *)(uintptr_t)0x60031018u;
    uint32_t result = status;

    if (status & 0x400u) {
        *ack = 0x400u;
        result = rwip_call(r_modules_funcs_p[180], result);
    }

    if (status & 0x800u) {
        *ack = 0x800u;
        result = rwip_call(r_modules_funcs_p[182], result);
    }

    if (status & 0x1u) {
        *ack = 0x1u;
        if (*(const volatile rwip_halfword_t *)(rwip_env + 0x16) & 0x1u)
            result = rwip_call(r_modules_funcs_p[185], result);
    }

    if (status & 0x8u) {
        *ack = 0x8u;
        result = rwip_call(r_modules_funcs_p[184], result);
    }

    if (status & 0x200u) {
        *ack = 0x200u;
        result = rwip_call(r_modules_funcs_p[178], result);
    }

    if (status & 0x80u) {
        *ack = 0x80u;
        result = rwip_call(r_modules_funcs_p[166], result);
    }

    if (status & 0x1000u) {
        *ack = 0x1000u;
        result = rwip_call(r_modules_funcs_p[175], result);
    }

    if (status & 0x80000u) {
        uint32_t previous = *ack;
        *ack = (previous & 0xfff7ffffu) | 0x80000u;
        return rwip_call(r_ip_funcs_p[70], result);
    }

    return result;
}
