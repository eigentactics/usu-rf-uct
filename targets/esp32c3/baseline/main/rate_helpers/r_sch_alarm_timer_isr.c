/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_alarm_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alarm_word_t;

/* On RV32 ILP32, this carries the two clock words in a0 and a1. */
typedef uint64_t (*alarm_clock_fn)(void);
typedef uint32_t (*alarm_rearm_fn)(uint64_t);
typedef void (*alarm_pop_fn)(void *);
typedef void (*alarm_callback_fn)(void *);
typedef void (*alarm_assert_fn)(int, const char *, int);

static uint32_t alarm_load_word(const void *address)
{
    return *(const volatile alarm_word_t *)address;
}

uint32_t r_sch_alarm_timer_isr(void)
{
    for (;;) {
        uint64_t now = ((alarm_clock_fn)r_modules_funcs_p[708 / 4])();
        uint32_t head = alarm_load_word(sch_alarm_env);

        if (head == 0)
            return (uint32_t)now;

        uint32_t deadline =
            alarm_load_word((const void *)((uintptr_t)head + 4u));
        uint32_t elapsed = ((uint32_t)now - deadline) & UINT32_C(0x0fffffff);

        if (elapsed > UINT32_C(0x07fffffe))
            return ((alarm_rearm_fn)r_ip_funcs_p[1800 / 4])(now);

        ((alarm_pop_fn)r_modules_funcs_p[64 / 4])(sch_alarm_env);

        uint32_t callback =
            alarm_load_word((const void *)((uintptr_t)head + 8u));
        if (callback != 0)
            ((alarm_callback_fn)(uintptr_t)callback)((void *)(uintptr_t)head);
        else
            ((alarm_assert_fn)r_plf_funcs_p[8 / 4])(0, "sch_alarm.c", 188);
    }
}
