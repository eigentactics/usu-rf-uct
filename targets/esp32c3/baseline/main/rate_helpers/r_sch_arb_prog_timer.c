/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint8_t sch_arb_env[];
extern uint8_t rwip_prog_delay[];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* On RV32 ILP32, the low and high words are returned in a0 and a1. */
typedef uint64_t (*read_clock_fn)(void);
typedef uint32_t (*program_timer_fn)(uint32_t, uint32_t);

static inline uint32_t load_word(const void *address)
{
    return *(const volatile alias_u32 *)address;
}

uint32_t r_sch_arb_prog_timer(void)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    void **table = *(void **volatile *)&r_modules_funcs_p;
    read_clock_fn read_clock = (read_clock_fn)((void *volatile *)table)[177];
    uint64_t now = read_clock();
    uint32_t min_clock = (uint32_t)now;
    uint32_t fine = (uint32_t)(now >> 32);
    uint32_t min_fine = fine + 400u;

    if (min_fine > 624u) {
        min_clock = (min_clock + 1u) & clock_mask;
        min_fine = fine - 225u;
    }

    const uint8_t *event = (const uint8_t *)(uintptr_t)load_word(sch_arb_env);
    table = *(void **volatile *)&r_modules_funcs_p;
    program_timer_fn program_timer =
        (program_timer_fn)((void *volatile *)table)[183];

    if (event == 0)
        return program_timer(UINT32_MAX, 0);

    uint32_t delay = *(const volatile uint8_t *)rwip_prog_delay;
    uint32_t clock = load_word(event + 4);
    fine = load_word(event + 8);
    clock = (clock - delay) & clock_mask;

    if (((clock - min_clock) & clock_mask) > UINT32_C(0x07fffffe)) {
        clock = min_clock;
        fine = min_fine;
    } else if (clock == min_clock && fine < min_fine) {
        fine = min_fine;
    }

    return program_timer(clock, fine);
}
