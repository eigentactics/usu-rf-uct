/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evtcntladv_fsm_print_start;
extern uint32_t evtcntladv_fsm_data_last;
extern int phy_printf(const char *, ...);

static uint32_t rw_evtcntladv_fsm_print_impl(uint32_t incoming_a0)
    __attribute__((used, noinline));

/* The original leaves a0 unchanged on paths that do not call phy_printf. */
__attribute__((naked))
uint32_t rw_evtcntladv_fsm_print(void)
{
    __asm__("tail rw_evtcntladv_fsm_print_impl");
}

static uint32_t rw_evtcntladv_fsm_print_impl(uint32_t incoming_a0)
{
    static const char *const messages[] = {
        "ECA_IDLE\n",
        "ECA_TXFETCH\n",
        "ECA_W4S\n",
        "ECA_TXADV\n",
        "ECA_RXFETCH\n",
        "ECA_IFS1\n",
        "ECA_RXREQ\n",
        "ECA_RXCHECK\n",
        "ECA_RXUP\n",
        "ECA_TXUP1\n",
        "ECA_IFS2\n",
        "ECA_TXRESP\n",
        "ECA_TXUP2\n",
        "ECA_WAITSTATE\n",
        "ECA_ERROR\n"
    };
    volatile uint32_t *const control = (volatile uint32_t *)(uintptr_t)0x60031250u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031254u;
    volatile uint32_t *const started = &evtcntladv_fsm_print_start;
    volatile uint32_t *const last = &evtcntladv_fsm_data_last;

    uint32_t value = *control;
    *control = value | 0x80u;
    value = *control;
    *control = (value & ~0x3fu) | 1u;

    uint32_t state = *status & 0x1fu;
    uint32_t result = incoming_a0;
    int changed;

    if (*started == 0u) {
        *started = 1u;
        changed = 1;
    } else {
        changed = (*last != state);
    }

    if (changed && state < sizeof messages / sizeof messages[0])
        result = (uint32_t)phy_printf(messages[state]);

    *last = state;
    return result;
}
