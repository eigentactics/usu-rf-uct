/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* RV32 ABI: the two words returned by r_rwip_time_get are in a0 and a1. */
typedef struct {
    uint32_t low;
    uint32_t high;
} sch_plan_time_result;

extern sch_plan_time_result r_rwip_time_get(void);
extern void r_assert_err(const char *, const char *, uint32_t);
extern void r_sch_plan_clock_wrap_offset_update(void);
extern uint32_t r_sch_plan_offset_max_calc(uint32_t, uint32_t,
                                           uint32_t, uint16_t);

extern uint8_t g_time_msb;
extern void *g_conflict_elt;
extern unsigned char sch_plan_env[];

/*
 * The listing does not contain the bytes of .LC0. Override this string
 * with those bytes if the zero-duration assertion diagnostic is needed.
 */
#ifndef SCH_PLAN_ASSERT_FILE
#define SCH_PLAN_ASSERT_FILE "sch_plan.c"
#endif

static uint32_t plan_load32(const void *base, size_t offset)
{
    uint32_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static uint16_t plan_load16(const void *base, size_t offset)
{
    uint16_t value;
    memcpy(&value, (const unsigned char *)base + offset, sizeof value);
    return value;
}

static void *plan_load_link(const void *base)
{
    void *value;
    memcpy(&value, base, sizeof value);
    return value;
}

static void plan_store32(void *base, size_t offset, uint32_t value)
{
    memcpy((unsigned char *)base + offset, &value, sizeof value);
}

uint32_t r_sch_plan_offset_req(uint32_t mode, uint32_t alternate,
                              void *request, const void *fixed_request)
{
    uint32_t duration;
    uint16_t handle;
    uint8_t parity = 0;

    if (mode == 1) {
        duration = plan_load32(fixed_request, 4);
        handle = plan_load16(fixed_request, 12);
    } else {
        duration = plan_load32(request, 8);
        if (mode == 0 && alternate != 0)
            duration = plan_load32(request, 12);
        handle = plan_load16(request, 16);
        parity = ((const unsigned char *)request)[19];
    }

    sch_plan_time_result now = r_rwip_time_get();
    uint8_t msb = (uint8_t)((now.low >> 27) & 1u);

    if (duration == 0)
        r_assert_err(NULL, SCH_PLAN_ASSERT_FILE, 204);

    uint8_t previous_msb = g_time_msb;
    g_conflict_elt = NULL;
    if (previous_msb != 0 && msb == 0)
        r_sch_plan_clock_wrap_offset_update();
    g_time_msb = msb;

    uint32_t period = mode == 1 ? plan_load32(fixed_request, 0)
                                : plan_load32(request, 20);
    if (period == 0 || duration == 0)
        return 1;

    uint32_t candidate = mode == 1 ? plan_load32(fixed_request, 8) : parity;
    void *head = plan_load_link(sch_plan_env);
    void *element = head;

    while (element != NULL) {
        if (candidate >= period)
            return 3;

        uint32_t other_duration =
            plan_load32(element, mode == 0 && alternate != 0 ? 16 : 12);
        uint32_t other_period = plan_load32(element, 4);

        if (other_period == 0 || other_duration == 0 ||
            plan_load16(element, 20) == handle)
            goto next_element;

        uint32_t cycle = period < other_period ? period : other_period;
        if (cycle < other_duration + duration)
            return 3;

        if (period % cycle != 0 || other_period % cycle != 0)
            goto next_element;

        uint32_t other_start = plan_load32(element, 8) % cycle;
        uint32_t start = candidate % cycle;
        uint32_t end = (duration - 1u) + start;
        uint32_t other_limit = other_duration + other_start;
        uint32_t other_end = other_limit - 1u;

        if (start < other_start) {
            if (end >= other_start || end >= other_end)
                goto overlap;
        } else {
            if (other_end >= start)
                goto overlap;
            if (end < other_start) {
                if (other_start == start && end >= other_end)
                    goto overlap;
            } else if (other_end < end && other_start == start) {
                goto overlap;
            }
        }

        if (other_end >= cycle && other_end % cycle >= start)
            goto overlap;
        if (end < cycle || end % cycle < other_start)
            goto next_element;

    overlap:
        if (mode == 1) {
            g_conflict_elt = element;
            return 3;
        }

        uint32_t next = other_limit % cycle;
        while (next <= candidate)
            next += cycle;
        if ((next & 1u) != (uint32_t)(parity != 0))
            ++next;
        candidate = next;
        element = head;
        continue;

    next_element:
        element = plan_load_link(element);
    }

    if (candidate >= period)
        return 3;

    if (mode == 0) {
        uint16_t current_handle = plan_load16(request, 16);
        uint32_t current_period = plan_load32(request, 20);
        plan_store32(request, 24, candidate);
        uint32_t maximum = r_sch_plan_offset_max_calc(
            current_period, duration, candidate, current_handle);
        plan_store32(request, 28, maximum);
    }

    return 0;
}
