/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evtschdl_fsm_print_start;
extern uint32_t evtschdl_fsm_data_last;
extern int phy_printf(const char *, ...);

uint32_t rw_evtschdl_fsm_print(void);

/*
 * The no-print path leaves a0 unchanged. Bind the entry point to a C
 * definition that receives the incoming a0 as its first RV32 ABI argument.
 */
uint32_t rw_evtschdl_fsm_print_entry(uint32_t incoming_a0)
    __asm__("rw_evtschdl_fsm_print");

uint32_t rw_evtschdl_fsm_print_entry(uint32_t incoming_a0)
{
    static const char *const state_format[8] = {
        "ES_IDLE\n",
        "ES_FETCH_MOD_ENTRY\n",
        "ES_FETCH_PTR_ENTRY\n",
        "ES_CHECK_ENTRY\n",
        "ES_UPDATE_ET\n",
        "ES_FETCH_CS_FORMAT\n",
        "ES_FETCH_CS_FCNTOFFSET\n",
        "ES_DEAD\n"
    };

    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)0x60031250u;
    volatile const uint32_t *const status =
        (volatile const uint32_t *)(uintptr_t)0x60031254u;

    uint32_t value = *control;
    *control = value | 0x80u;
    value = *control;
    *control = value & ~UINT32_C(0x3f);

    const uint32_t state = *status & 7u;
    uint32_t result = incoming_a0;

    if (evtschdl_fsm_print_start == 0u) {
        evtschdl_fsm_print_start = 1u;
        result = (uint32_t)phy_printf(state_format[state]);
    } else if (evtschdl_fsm_data_last != state) {
        result = (uint32_t)phy_printf(state_format[state]);
    }

    evtschdl_fsm_data_last = state;
    return result;
}
