/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;
extern uint32_t pm_coex_schm_overall_period_get(void);
extern void pm_wake_up(void);
extern uint32_t pm_wake_done(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);

/* These accesses use the aligned, little-endian RV32 layout of g_pm. */
typedef uint16_t pm_halfword __attribute__((__may_alias__));
typedef uint32_t pm_word __attribute__((__may_alias__));

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)

static uint8_t pm_read8(unsigned offset)
{
    return *(volatile uint8_t *)(PM_BYTES + offset);
}

static uint16_t pm_read16(unsigned offset)
{
    return *(volatile pm_halfword *)(PM_BYTES + offset);
}

static uint32_t pm_read32(unsigned offset)
{
    return *(volatile pm_word *)(PM_BYTES + offset);
}

static uint64_t pm_join_words(uint32_t lo, uint32_t hi)
{
    return ((uint64_t)hi << 32) | lo;
}

static uint64_t pm_read64(unsigned offset)
{
    uint32_t lo = pm_read32(offset);
    uint32_t hi = pm_read32(offset + 4);
    return pm_join_words(lo, hi);
}

static void pm_write64(unsigned offset, uint64_t value)
{
    *(volatile pm_word *)(PM_BYTES + offset) = (uint32_t)value;
    *(volatile pm_word *)(PM_BYTES + offset + 4) = (uint32_t)(value >> 32);
}

static uint64_t pm_clamp_negative(uint64_t value)
{
    return (value >> 63) ? UINT64_C(0) : value;
}

/* The return types model the RV32 result registers. Some exits forward
 * the low result register from the most recent external call. */
typedef uint32_t (*pm_osi_word_fn)(void);
typedef uint64_t (*pm_osi_clock_fn)(void);
typedef uint32_t (*pm_osi_disarm_fn)(void *);
typedef uint32_t (*pm_osi_arm_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*pm_osi_request_fn)(uint32_t, uint32_t, uint32_t);

#define PM_OSI(type, offset) ((type)g_osi_funcs_p[(offset) / 4u])

uint32_t pm_coex_separate_connectionless_window(void)
{
    uint32_t result = PM_OSI(pm_osi_word_fn, 400)();
    if (result == 0)
        return result;
    if (pm_read8(PM_OFFSET(disconnected_state)) <= PM_DISCONNECTED_ENABLED &&
        pm_read8(PM_OFFSET(started)) == 0)
        return result;

    uint64_t now = PM_OSI(pm_osi_clock_fn, 264)();
    result = (uint32_t)now;

    if (pm_read8(PM_OFFSET(connectionless_awake)) != 0 &&
        pm_read16(PM_OFFSET(connectionless_wake_interval)) != 0) {
        result = PM_OSI(pm_osi_disarm_fn, 228)(
            (uint8_t *)PM_BYTES + PM_OFFSET(connectionless_wake_window_timer));

        uint32_t window_lo = pm_read32(PM_OFFSET(connectionless_window_time));
        uint32_t start_lo = pm_read32(PM_OFFSET(connectionless_window_start));
        uint32_t window_hi =
            pm_read32(PM_OFFSET(connectionless_window_time) + 4u);
        uint32_t start_hi =
            pm_read32(PM_OFFSET(connectionless_window_start) + 4u);
        uint64_t end = pm_join_words(start_lo, start_hi)
                     + pm_join_words(window_lo, window_hi);
        pm_write64(PM_OFFSET(connectionless_window_time),
                   pm_clamp_negative(end - now));
    }

    uint64_t window = pm_read64(PM_OFFSET(connectionless_window_time));
    uint64_t deadline = pm_read64(PM_OFFSET(wifi_slice_end));
    uint32_t delay;

    if (window == 0)
        goto idle;

    uint32_t interval = pm_read16(PM_OFFSET(connectionless_wake_interval));
    if (interval == 0) {
        PM_OSI(pm_osi_disarm_fn, 228)(
            (uint8_t *)PM_BYTES +
            PM_OFFSET(connectionless_wake_interval_timer));

        /* The arm entry is fetched before either scale-factor call. */
        pm_osi_arm_fn arm = PM_OSI(pm_osi_arm_fn, 240);
        uint32_t period = pm_coex_schm_overall_period_get();
        uint32_t scale = PM_OSI(pm_osi_word_fn, 440)();
        result = arm((uint8_t *)PM_BYTES +
                     PM_OFFSET(connectionless_wake_interval_timer),
                     period * scale * UINT32_C(100), 0);

        if (now >= deadline)
            goto idle;

        uint64_t remaining = pm_read64(PM_OFFSET(wifi_slice_end)) - now;
        delay = (uint32_t)remaining;
        result = PM_OSI(pm_osi_request_fn, 408)(1, 0, delay);
        if (remaining == 0)
            goto idle;
    } else if (now < deadline) {
        uint64_t remaining = deadline - now;
        delay = (uint32_t)(remaining < window ? remaining : window);
        PM_OSI(pm_osi_request_fn, 408)(1, 0, (uint32_t)remaining);
    } else {
        uint64_t next = pm_clamp_negative(
            pm_read64(PM_OFFSET(connectionless_interval_start)) +
            interval * UINT32_C(1000) - now);
        uint64_t limit = pm_clamp_negative(
            deadline + pm_read64(PM_OFFSET(coex_period_rest)) - now);

        if (next < limit) {
            delay = (uint32_t)window;
            PM_OSI(pm_osi_request_fn, 408)(38, 0, delay);
        } else {
            uint64_t gap = next - limit;
            if ((gap << 1) >= window)
                goto idle;

            uint64_t remaining = limit + window - next;
            delay = (uint32_t)remaining;
            result = PM_OSI(pm_osi_request_fn, 408)(38, 0, delay);
            if (remaining == 0)
                goto idle;
        }
    }

    if (pm_read8(PM_OFFSET(connectionless_awake)) == 0) {
        pm_wake_up();
        *(volatile uint8_t *)(PM_BYTES + PM_OFFSET(connectionless_awake)) = 1;
        wifi_gpio_debug(17, 0);
    }
    if (pm_read16(PM_OFFSET(connectionless_wake_interval)) != 0)
        PM_OSI(pm_osi_arm_fn, 240)(
            (uint8_t *)PM_BYTES + PM_OFFSET(connectionless_wake_window_timer),
            delay, 0);

    now = PM_OSI(pm_osi_clock_fn, 264)();
    pm_write64(PM_OFFSET(connectionless_window_start), now);
    return (uint32_t)now;

idle:
    if (pm_read8(PM_OFFSET(connectionless_awake)) == 0)
        return result;

    *(volatile uint8_t *)(PM_BYTES + PM_OFFSET(connectionless_awake)) = 0;
    wifi_gpio_debug(17, 1);
    return pm_wake_done();
}
