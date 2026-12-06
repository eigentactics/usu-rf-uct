/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef struct {
    uint32_t hs;
    uint32_t hus;
} rwip_time_result_t;

typedef struct {
    uint32_t reserved;
    uint32_t hs;
    uint32_t hus;
} sch_arb_timer_event_t;

typedef struct {
    const sch_arb_timer_event_t *head;
} sch_arb_timer_env_t;

extern sch_arb_timer_env_t sch_arb_env;
extern uint8_t rwip_prog_delay;

extern rwip_time_result_t r_rwip_time_get(void);
extern void r_rwip_timer_hus_set(uint32_t hs, uint32_t hus);
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t hs, uint32_t hus);

uint32_t r_sch_arb_prog_timer(void)
{
    const uint32_t hs_mask = UINT32_C(0x0fffffff);
    const rwip_time_result_t now = r_rwip_time_get();
    uint32_t min_hs = now.hs;
    uint32_t min_hus = now.hus + UINT32_C(400);

    if (min_hus > UINT32_C(624)) {
        min_hs = (now.hs + UINT32_C(1)) & hs_mask;
        min_hus = now.hus - UINT32_C(225);
    }

    const sch_arb_timer_event_t *event = sch_arb_env.head;
    uint32_t timer_hs = UINT32_MAX;
    uint32_t timer_hus = 0;

    if (event != 0) {
        const uint32_t delay = rwip_prog_delay;
        timer_hs = (event->hs - delay) & hs_mask;
        timer_hus = event->hus;

        const uint32_t delta = (timer_hs - min_hs) & hs_mask;
        if (delta > UINT32_C(0x07fffffe)) {
            timer_hs = min_hs;
            timer_hus = min_hus;
        } else if (timer_hs == min_hs && timer_hus < min_hus) {
            timer_hus = min_hus;
        }
    }

    r_rwip_timer_hus_set(timer_hs, timer_hus);
    return r_ble_log_internal_x2(UINT32_C(0x20090227), timer_hs, timer_hus);
}
