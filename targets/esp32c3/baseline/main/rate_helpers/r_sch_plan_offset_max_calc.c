/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_plan_env[];
extern void **r_plf_funcs_p;

/* The scheduler fields are naturally aligned on the pinned RV32 target. */
typedef uint32_t plan_word_t __attribute__((__may_alias__));
typedef uint16_t plan_half_t __attribute__((__may_alias__));
typedef void (*plan_report_fn)(const char *, const char *, int);

static uint32_t plan_load_word(const void *address)
{
    return *(const plan_word_t *)address;
}

static uint16_t plan_load_half(const void *address)
{
    return *(const plan_half_t *)address;
}

static uint32_t plan_remu(uint32_t value, uint32_t divisor)
{
    return divisor != 0 ? value % divisor : value;
}

static void plan_report(int line)
{
    plan_report_fn report = (plan_report_fn)r_plf_funcs_p[2];
    report((const char *)0, "sch_plan.c", line);
}

uint32_t r_sch_plan_offset_max_calc(uint32_t interval, uint32_t duration,
                                   uint32_t offset, uint32_t excluded_id)
{
    uint32_t node_address = plan_load_word(sch_plan_env);
    uint32_t limit = interval - 1u + offset;
    const uint32_t end = offset + duration;

    while (node_address != 0) {
        const uint8_t *node = (const uint8_t *)(uintptr_t)node_address;

        if (plan_load_half(node + 20) != excluded_id) {
            uint32_t step = plan_load_word(node + 4);
            if (interval < step)
                step = interval;

            if (step == 0)
                plan_report(149);

            if (plan_remu(interval, step) == 0 &&
                plan_remu(plan_load_word(node + 4), step) == 0) {
                uint32_t candidate = plan_remu(plan_load_word(node + 8), step);

                while (candidate <= offset)
                    candidate += step;

                if (candidate < end)
                    plan_report(165);

                candidate -= duration;
                if (candidate < limit)
                    limit = candidate;
            }
        }

        node_address = plan_load_word(node);
    }

    return plan_remu(limit, interval);
}
