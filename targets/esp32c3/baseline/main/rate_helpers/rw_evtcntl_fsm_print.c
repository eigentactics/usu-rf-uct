/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evtcntl_fsm_print_start;
extern uint32_t evtcntl_fsm_data_last;
extern int phy_printf(const char *, ...);

static uint32_t rw_evtcntl_fsm_print_impl(uint32_t incoming_a0)
    __asm__("rw_evtcntl_fsm_print_impl")
    __attribute__((used, noinline));

static uint32_t rw_evtcntl_fsm_print_impl(uint32_t incoming_a0)
{
    static const char *const formats[8] = {
        "EC_IDLE\n",
        "EC_FETCH_CS\n",
        "EC_MASTER\n",
        "EC_SLAVE\n",
        "EC_ISO0MASTER\n",
        "EC_ISO0SLAVE\n",
        "EC_ADVERT\n",
        "EC_SCANINIT\n"
    };
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031250u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031254u;
    volatile uint32_t *const started = &evtcntl_fsm_print_start;
    volatile uint32_t *const last = &evtcntl_fsm_data_last;
    uint32_t result = incoming_a0;

    *control = *control | 0x80u;
    *control = (*control & ~0x3fu) | 1u;

    uint32_t state = (*status >> 5) & 7u;

    if (*started == 0u) {
        *started = 1u;
        result = (uint32_t)phy_printf(formats[state]);
    } else if (*last != state) {
        result = (uint32_t)phy_printf(formats[state]);
    }

    *last = state;
    return result;
}

/* The original leaves a0 unchanged on the no-print path. */
__attribute__((naked))
uint32_t rw_evtcntl_fsm_print(void)
{
    __asm__("tail rw_evtcntl_fsm_print_impl");
}
