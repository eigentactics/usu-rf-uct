/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];
extern void **r_plf_funcs_p;
extern int __clzsi2(uint32_t);

typedef uint32_t event_word __attribute__((__may_alias__));

static uint32_t load_event_word(uint32_t offset)
{
    return *(const volatile event_word *)(ke_event_env + offset);
}

/* Capture the machine return register even for hooks declared void. */
static inline uint32_t call_hook(uintptr_t target, uint32_t arg0,
                                 uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    register uint32_t a0 __asm__("a0") = arg0;
    register uint32_t a1 __asm__("a1") = arg1;
    register uint32_t a2 __asm__("a2") = arg2;
    register uint32_t a3 __asm__("a3") = arg3;

    __asm__ volatile (
        "jalr ra, 0(%[target])"
        : "+r"(a0), "+r"(a1), "+r"(a2), "+r"(a3)
        : [target] "r"(target)
        : "ra", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return a0;
}

static const char event_source[] = "ke_event.c";

static uint32_t schedule_impl(uint32_t result)
    __asm__("r_ke_event_schedule_impl") __attribute__((used, noinline));

static uint32_t schedule_impl(uint32_t result)
{
    uint32_t pending;

    while ((pending = load_event_word(0)) != 0) {
        result = (uint32_t)__clzsi2(pending);
        uint32_t event = (uint8_t)(31u - result);

        if (event > 14u) {
            result = call_hook((uintptr_t)r_plf_funcs_p[3],
                               event, pending, (uintptr_t)event_source, 189u);
        }

        uintptr_t callback = load_event_word(4u + 4u * event);
        if (callback != 0) {
            result = call_hook(callback, result, 0, 0, 0);
        } else {
            result = call_hook((uintptr_t)r_plf_funcs_p[2],
                               0, (uintptr_t)event_source, 201u, 0);
        }
    }

    return result;
}

/* With no pending events, the original returns the incoming a0 unchanged. */
__attribute__((naked))
uint32_t r_ke_event_schedule(void)
{
    __asm__("tail r_ke_event_schedule_impl");
}
