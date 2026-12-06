/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern uint32_t pm_coex_schm_overall_period_get(void);
extern void pm_coex_schm_process_restart(void);
extern uint32_t pm_is_sleeping(void);
extern uint32_t hal_pm_unblock_txq(void);
extern uint32_t ppCheckTxConnTrafficIdle(uint32_t);
extern uint32_t pm_go_to_wake(uint32_t, uint32_t);

typedef uint32_t pm_word_t __attribute__((__may_alias__));

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)
#define PM_BYTE(offset) (*(volatile uint8_t *)&PM_BYTES[(offset)])
#define PM_WORD(offset) (*(volatile pm_word_t *)(void *)&PM_BYTES[(offset)])
#define OSI_SLOT(offset) (g_osi_funcs_p[(offset) / 4u])

typedef void (*osi_timer_stop_fn)(void *);
typedef uint32_t (*osi_query_fn)(void);
typedef void (*osi_interval_fn)(uint32_t);
typedef void (*osi_update_fn)(uint32_t, uint32_t, uint32_t);

uint32_t pm_coex_tbtt_process(uint32_t lo, uint32_t hi)
{
    uint32_t result;

    ((osi_timer_stop_fn)OSI_SLOT(228))(
        (uint8_t *)PM_BYTES + PM_OFFSET(coex_slice_timer));
    PM_BYTE(PM_OFFSET(wifi_slice)) = 1;

    if (((osi_query_fn)OSI_SLOT(400))() == 0) {
        result = pm_is_sleeping();
        if (result != 0)
            return result;

        if (PM_BYTE(PM_OFFSET(started)) != 0 &&
            (PM_BYTE(PM_OFFSET(on_channel)) == 0 ||
             PM_BYTE(PM_OFFSET(reserved_21e)) != 0))
            return result;

        (void)hal_pm_unblock_txq();
        result = ppCheckTxConnTrafficIdle(1);
        if (result != 0 && PM_BYTE(PM_OFFSET(on_channel)) != 0)
            return pm_go_to_wake(0, 1);
        return result;
    }

    if (PM_BYTE(PM_OFFSET(on_channel)) == 0) {
        uint32_t delta = PM_WORD(PM_OFFSET(beacon_interval));
        lo += delta;
        hi += (lo < delta);
        PM_WORD(PM_OFFSET(coex_slice_deadline)) = lo;
        PM_WORD(PM_OFFSET(coex_slice_deadline) + 4u) = hi;
    } else {
        uint32_t period = pm_coex_schm_overall_period_get();
        uint32_t interval = PM_WORD(PM_OFFSET(beacon_interval));
        uint32_t delta = period * interval;
        lo += delta;
        hi += (lo < delta);

        uint8_t restart = PM_BYTE(PM_OFFSET(on_channel));
        PM_WORD(PM_OFFSET(coex_slice_deadline)) = lo;
        PM_WORD(PM_OFFSET(coex_slice_deadline) + 4u) = hi;

        if (restart != 0) {
            ((osi_interval_fn)OSI_SLOT(436))(interval / 100u);
            pm_coex_schm_process_restart();
            void **table = g_osi_funcs_p;
            uint32_t value = PM_WORD(PM_OFFSET(beacon_timeout));
            ((osi_update_fn)table[408u / 4u])(0, 0, value);
        }
    }

    PM_WORD(PM_OFFSET(coex_active_count)) = 0;
    result = pm_is_sleeping();
    if (result == 0 &&
        (PM_BYTE(PM_OFFSET(started)) == 0 ||
         (PM_BYTE(PM_OFFSET(on_channel)) != 0 &&
          PM_BYTE(PM_OFFSET(reserved_21e)) == 0))) {
        /* This path can return the value left in a0 by the HAL call. */
        result = hal_pm_unblock_txq();
    }

    if ((PM_WORD(PM_OFFSET(sleep_type)) == 0 ||
         PM_BYTE(PM_OFFSET(wake_deferred)) != 0) &&
        PM_BYTE(PM_OFFSET(on_channel)) != 0) {
        PM_BYTE(PM_OFFSET(wake_deferred)) = 0;
        return pm_go_to_wake(1, 0);
    }

    return result;
}
