/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_alarm_env[];
extern void **r_modules_funcs_p;

typedef uint32_t alarm_word_t __attribute__((__may_alias__));

typedef struct {
    uint32_t half_slot;
    uint32_t half_us;
} alarm_clock_t;

typedef alarm_clock_t (*alarm_clock_fn)(void);
typedef uint32_t (*alarm_program_fn)(uint32_t);

uint32_t r_sch_alarm_prog(void)
{
    uint32_t head = *(volatile alarm_word_t *)(void *)sch_alarm_env;
    void **modules = *(void **volatile *)&r_modules_funcs_p;

    if (head == 0) {
        alarm_program_fn program =
            (alarm_program_fn)((void *volatile *)modules)[724 / 4];
        return program(UINT32_MAX);
    }

    volatile alarm_word_t *deadline =
        (volatile alarm_word_t *)(uintptr_t)(head + UINT32_C(4));
    alarm_clock_fn read_clock =
        (alarm_clock_fn)((void *volatile *)modules)[708 / 4];
    alarm_clock_t now = read_clock();

    const uint32_t mask = UINT32_C(0x0fffffff);
    uint32_t advance =
        UINT32_C(624) - now.half_us <= UINT32_C(400) ? 2u : 1u;
    uint32_t earliest = (now.half_slot + advance) & mask;

    if (((*deadline - earliest) & mask) > UINT32_C(0x07fffffe))
        *deadline = earliest;

    modules = *(void **volatile *)&r_modules_funcs_p;
    uint32_t target = *deadline;
    alarm_program_fn program =
        (alarm_program_fn)((void *volatile *)modules)[724 / 4];
    return program(target);
}
