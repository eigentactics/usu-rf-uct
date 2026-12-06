/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/mac_regs.h"
#include "pp/pm.h"

extern uint8_t pm_coex_schm_overall_period_get(void);
extern void wifi_log(int, int, int, const char *, ...);

#define PM_BYTES ((uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)
#define OSI_INDEX(field) \
    (offsetof(struct wifi_osi_funcs, field) / sizeof(void *))

static inline uint32_t pm_load32(size_t offset)
{
    uint32_t value;
    memcpy(&value, PM_BYTES + offset, sizeof value);
    return value;
}

static inline void pm_store32(size_t offset, uint32_t value)
{
    memcpy(PM_BYTES + offset, &value, sizeof value);
}

static inline uint64_t pm_join32(uint32_t lo, uint32_t hi)
{
    return ((uint64_t)hi << 32) | lo;
}

static inline uint32_t coex_period_us(void)
{
    uint32_t period = pm_coex_schm_overall_period_get();
    uint32_t scale = ((uint32_t (*)(void))
        ((void *volatile *)(void *)g_osi_funcs_p)
            [OSI_INDEX(_coex_schm_interval_get)])();
    return period * scale * UINT32_C(100);
}

void pm_coex_recalculate_wifi_time_slice(uint64_t now, uint32_t force)
{
    if (((uint32_t (*)(void))
         ((void *volatile *)(void *)g_osi_funcs_p)
             [OSI_INDEX(_coex_status_get)])() == 0)
        return;

    if (force == 0) {
        uint32_t start_lo = pm_load32(PM_OFFSET(wifi_slice_end));
        uint32_t length_lo = pm_load32(PM_OFFSET(coex_period_rest));
        uint32_t start_hi = pm_load32(PM_OFFSET(wifi_slice_end) + 4u);
        uint32_t length_hi = pm_load32(PM_OFFSET(coex_period_rest) + 4u);
        uint64_t end = pm_join32(start_lo, start_hi)
                     + pm_join32(length_lo, length_hi);
        if (now < end)
            return;
    }

    uint32_t period = coex_period_us();
    uint32_t hw_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    uint32_t base_lo = pm_load32(PM_OFFSET(last_tbtt_time));
    uint32_t base_hi = pm_load32(PM_OFFSET(last_tbtt_time) + 4u);
    uint64_t phase = ((uint64_t)hw_time - pm_join32(base_lo, base_hi))
                   % (uint64_t)period;

    const uint8_t *scheme =
        ((const uint8_t *(*)(uint32_t))
         ((void *volatile *)(void *)g_osi_funcs_p)
             [OSI_INDEX(_coex_schm_get_phase_by_idx)])(0);
    if (scheme == NULL) {
        wifi_log(6, 0x1000, 1, "%s %d", "pm_coex.c", 89);
        for (;;) {
        }
    }

    uint32_t factor = ((uint32_t (*)(void))
        ((void *volatile *)(void *)g_osi_funcs_p)
            [OSI_INDEX(_coex_schm_curr_period_get)])();
    uint32_t scale = ((uint32_t (*)(void))
        ((void *volatile *)(void *)g_osi_funcs_p)
            [OSI_INDEX(_coex_schm_interval_get)])();
    uint32_t offset = (uint32_t)scheme[0] * scale * factor;
    uint64_t start = now - phase + (uint64_t)offset;

    uint8_t use_configured_lead = PM_BYTES[PM_OFFSET(started)];
    pm_store32(PM_OFFSET(wifi_slice_end), (uint32_t)start);
    pm_store32(PM_OFFSET(wifi_slice_end) + 4u, (uint32_t)(start >> 32));

    uint32_t lead = use_configured_lead
                  ? pm_load32(PM_OFFSET(sleep_delay_time)) : UINT32_C(1000);
    uint64_t deadline = start - (uint64_t)lead;
    pm_store32(PM_OFFSET(coex_slice_deadline), (uint32_t)deadline);
    pm_store32(PM_OFFSET(coex_slice_deadline) + 4u,
               (uint32_t)(deadline >> 32));

    uint64_t length = (uint64_t)coex_period_us() - (uint64_t)offset;
    pm_store32(PM_OFFSET(coex_period_rest) + 4u, (uint32_t)(length >> 32));
    pm_store32(PM_OFFSET(coex_period_rest), (uint32_t)length);

    void *timer = PM_BYTES + PM_OFFSET(coex_slice_timer);
    ((void (*)(void *))((void *volatile *)(void *)g_osi_funcs_p)
        [OSI_INDEX(_timer_disarm)])(timer);

    uint32_t deadline_hi = pm_load32(PM_OFFSET(coex_slice_deadline) + 4u);
    uint32_t deadline_lo = pm_load32(PM_OFFSET(coex_slice_deadline));
    if (now < pm_join32(deadline_lo, deadline_hi)) {
        PM_BYTES[PM_OFFSET(wifi_slice)] = 1;
        ((void (*)(void *, uint32_t, uint32_t))
         ((void *volatile *)(void *)g_osi_funcs_p)[OSI_INDEX(_timer_arm_us)])(
            timer, deadline_lo - (uint32_t)now, 0);
    } else {
        PM_BYTES[PM_OFFSET(wifi_slice)] = 0;
    }
}
