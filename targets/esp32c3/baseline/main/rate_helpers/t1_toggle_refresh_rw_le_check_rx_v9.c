/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_error_print(void);
extern void rw_le_v9_evt_refresh_check_rx(uint32_t address, uint32_t enable);
extern void rw_evtv9_cntl_fsm_print(void);
extern uint32_t rw_evtv9_schdl_fsm_print(void);

uint32_t t1_toggle_refresh_rw_le_check_rx_v9(void)
{
    volatile uint32_t *const reg0 =
        (volatile uint32_t *)(uintptr_t)0x60020000u;
    volatile uint32_t *const reg7c =
        (volatile uint32_t *)(uintptr_t)0x6002007cu;

    *reg0 |= 0x400u;
    *reg7c |= 1u;

    rw_le_v9_error_print();
    rw_le_v9_evt_refresh_check_rx(0x3fcd0100u, 1u);
    rw_evtv9_cntl_fsm_print();
    uint32_t result = rw_evtv9_schdl_fsm_print();

    *reg0 |= 0x400u;
    return result;
}
