/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

static uint32_t load16(const void *base, unsigned offset)
{
    return *(const volatile u16_alias *)((const uint8_t *)base + offset);
}

static uint32_t load32(const void *base, unsigned offset)
{
    return *(const volatile u32_alias *)((const uint8_t *)base + offset);
}

static void store32(void *base, unsigned offset, uint32_t value)
{
    *(volatile u32_alias *)((uint8_t *)base + offset) = value;
}

typedef void *(*get_pointer_fn)(void);
/* r_ip_funcs_p[316] = r_llm_plan_elt_get(link_id): retail forwards entry a0. */
typedef void *(*plan_elt_get_fn)(uint32_t);
typedef uint32_t (*link_value_fn)(uint32_t);
typedef void (*plan_remove_fn)(void *);
typedef uint32_t (*plan_set_fn)(void *);
typedef uint32_t (*link_durations_fn)(uint32_t, uint16_t *, uint16_t *);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static void plan_assert(uint32_t line)
{
    ((assert_fn)r_plf_funcs_p[8 / 4])(0, "llc_con_upd.c", line);
}

static uint8_t plan_mode(void)
{
    const uint8_t *config =
        ((get_pointer_fn)r_plf_funcs_p[56 / 4])();

    return config[21];
}

uint32_t r_llc_con_plan_set_update(uint32_t link_id, void *update)
{
    const void *env = (const void *)(uintptr_t)load32(llc_env, link_id * 4u);
    void *plan = ((plan_elt_get_fn)r_ip_funcs_p[1264 / 4])(link_id);
    uint32_t duration12 = 2;
    uint32_t duration16 = 2;

    if (update != 0) {
        duration12 = load16(update, 16);
        if (duration12 < 2)
            duration12 = 2;

        duration16 = load16(update, 18);
        if (duration16 < 2)
            duration16 = 2;
    }

    uint32_t offset = ((link_value_fn)r_ip_funcs_p[884 / 4])(link_id);
    uint32_t interval = load16(env, 14) * 2u;

    if (plan == 0)
        plan_assert(933);
    if (interval == 0)
        plan_assert(934);

    ((plan_remove_fn)r_ip_funcs_p[1780 / 4])(plan);

    uint32_t flags = load16(env, 66);
    store32(plan, 4, interval);
    store32(plan, 8, offset);
    store32(plan, 12, duration12);
    store32(plan, 16, duration16);

    if ((flags & 1u) == 0) {
        uint32_t adjusted = interval - 1u + offset;

        if (interval == 0)
            plan_assert(148);
        else
            adjusted %= interval;

        store32(plan, 12, load32(plan, 12) + 3u);
        store32(plan, 16, load32(plan, 16) + 3u);
        store32(plan, 8, adjusted);
    }

    if (plan_mode() == 1) {
        link_value_fn get_value = (link_value_fn)r_ip_funcs_p[832 / 4];
        uint32_t old_duration = load32(plan, 16);
        uint32_t duration = (get_value(link_id) >> 1) / 625u;
        store32(plan, 16, duration < old_duration ? old_duration : duration);

        get_value = (link_value_fn)r_ip_funcs_p[832 / 4];
        old_duration = load32(plan, 12);
        duration = (get_value(link_id) >> 1) / 625u;
        store32(plan, 12, duration < old_duration ? old_duration : duration);
    } else if (plan_mode() == 2) {
        uint16_t durations[2];

        if (((link_durations_fn)r_ip_funcs_p[836 / 4])
                (link_id, &durations[0], &durations[1]) == 0) {
            store32(plan, 16, durations[0]);
            store32(plan, 12, durations[1]);
        }
    }

    return ((plan_set_fn)r_ip_funcs_p[1788 / 4])(plan);
}
