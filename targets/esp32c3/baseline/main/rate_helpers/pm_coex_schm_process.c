/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/mac_regs.h"
#include "pp/pm.h"

extern void **g_osi_funcs_p;

extern uint32_t ppCheckTxIdle(uint32_t);
extern void pm_disconnected_wake(void);
extern uint32_t pm_coex_schm_overall_period_get(void);
extern void pm_coex_separate_connectionless_window(void);
extern uint32_t pm_is_sleeping(void);
extern uint32_t hal_pm_unblock_txq(void);
extern void wifi_gpio_debug(uint32_t, uint32_t);

typedef uint32_t pm_word __attribute__((__may_alias__));
typedef uint32_t (*osi_word_fn)(void);
typedef uint64_t (*osi_time_fn)(void);
typedef uint32_t (*osi_request_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*osi_timer_stop_fn)(void *);
typedef uint32_t (*osi_timer_arm_fn)(void *, uint32_t, uint32_t);
typedef const volatile uint8_t *(*osi_schedule_fn)(void);

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)

static uint32_t pm_load_word(unsigned offset)
{
    return *(const volatile pm_word *)(PM_BYTES + offset);
}

static void pm_store_word(unsigned offset, uint32_t value)
{
    *(volatile pm_word *)(PM_BYTES + offset) = value;
}

static uint8_t pm_load_byte(unsigned offset)
{
    return *(const volatile uint8_t *)(PM_BYTES + offset);
}

static uint32_t pm_request_until(uint32_t deadline_low)
{
    void **osi = g_osi_funcs_p;
    osi_request_fn request = (osi_request_fn)osi[408 / 4];
    uint32_t now_low = (uint32_t)((osi_time_fn)osi[264 / 4])();

    return request(1, 0, deadline_low - now_low);
}

uint32_t pm_coex_schm_process(void)
{
    const volatile uint8_t *schedule =
        ((osi_schedule_fn)g_osi_funcs_p[448 / 4])();

    if (schedule == 0)
        return 0;

    uint64_t start = ((osi_time_fn)g_osi_funcs_p[264 / 4])();
    uint32_t scale = ((osi_word_fn)g_osi_funcs_p[444 / 4])();
    uint32_t result = ((osi_word_fn)g_osi_funcs_p[440 / 4])();
    uint32_t delta = (uint32_t)schedule[0] * result * scale;
    uint64_t deadline = start + delta;
    uint32_t deadline_low = (uint32_t)deadline;

    if (schedule[1] & 2u) {
        if (pm_load_word(PM_OFFSET(coex_schm_status)) & ~UINT32_C(64)) {
            (void)pm_request_until(deadline_low);
        } else {
            if (ppCheckTxIdle(1)) {
                (void)pm_request_until(deadline_low);
                pm_disconnected_wake();
            }
            *(volatile uint8_t *)(PM_BYTES + PM_OFFSET(wifi_slice)) = 1;
        }

        pm_store_word(PM_OFFSET(wifi_slice_end), deadline_low);
        pm_store_word(PM_OFFSET(wifi_slice_end) + 4u,
                      (uint32_t)(deadline >> 32));

        uint32_t period = pm_coex_schm_overall_period_get();
        uint32_t unit = ((osi_word_fn)g_osi_funcs_p[440 / 4])();
        uint32_t span = period * unit * UINT32_C(100);
        uint32_t remaining = span - delta;
        pm_store_word(PM_OFFSET(coex_period_rest), remaining);
        pm_store_word(PM_OFFSET(coex_period_rest) + 4u,
                      UINT32_C(0) - (uint32_t)(span < remaining));

        pm_coex_separate_connectionless_window();
        result = pm_is_sleeping();
        if (result == 0 &&
            (pm_load_byte(PM_OFFSET(started)) == 0 ||
             (pm_load_byte(PM_OFFSET(on_channel)) != 0 &&
              pm_load_byte(PM_OFFSET(reserved_21e)) == 0))) {
            result = hal_pm_unblock_txq();
        }
    }

    if (schedule[1] & 1u) {
        wifi_gpio_debug(7, 0);

        uint32_t advance = pm_load_byte(PM_OFFSET(started))
                         ? pm_load_word(PM_OFFSET(sleep_delay_time)) : 1000u;
        uint64_t timer_deadline = deadline - advance;
        pm_store_word(PM_OFFSET(coex_slice_deadline), (uint32_t)timer_deadline);
        pm_store_word(PM_OFFSET(coex_slice_deadline) + 4u,
                      (uint32_t)(timer_deadline >> 32));

        void *timer = (uint8_t *)PM_BYTES + PM_OFFSET(coex_slice_timer);
        ((osi_timer_stop_fn)g_osi_funcs_p[228 / 4])(timer);

        void **osi = g_osi_funcs_p;
        uint32_t timer_low = pm_load_word(PM_OFFSET(coex_slice_deadline));
        osi_timer_arm_fn arm = (osi_timer_arm_fn)osi[240 / 4];
        uint32_t now_low = (uint32_t)((osi_time_fn)osi[264 / 4])();
        result = arm(timer, timer_low - now_low, 0);
    }

    if (schedule[1] & 4u) {
        result = pm_is_sleeping();
        if (result == 0)
            result = pm_request_until(deadline_low);

        volatile uint32_t *reg =
            (volatile uint32_t *)(uintptr_t)WIFI_MAC_TXQ_BLOCK_REG;
        uint32_t value = *reg;
        *reg = value | WIFI_MAC_TXQ_BLOCK_SLEEP_MASK;
    }

    return result;
}
