/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t btdm_pwr_state[];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;

/* These signatures describe the live a0 register at the RV32 call
 * boundaries, including paths that return it without modification. */
extern uint32_t coex_schm_wakeup_flag_get(uint32_t);
extern uint32_t coex_schm_process_in_active(uint32_t);
extern uint32_t rw_schedule(uint32_t);
extern uint32_t ble_try_turn_on_pll_track(uint32_t);

typedef uint32_t (*a0_call_t)(uint32_t);
typedef uint32_t (*assert_call_t)(uint32_t, const char *, uint32_t);
typedef uint32_t state_word_t __attribute__((__may_alias__));

uint32_t btdm_rw_run(uint32_t event)
{
    volatile state_word_t *const state =
        (volatile state_word_t *)(void *)btdm_pwr_state;
    uint32_t a0 = event;

    if (*state == 4u) {
        a0 = ((a0_call_t)r_plf_funcs_p[14])(a0);
        if (((const volatile uint8_t *)(uintptr_t)a0)[14] == 1u) {
            a0_call_t wake = (a0_call_t)r_osi_funcs_p[42];
            if (wake != 0)
                a0 = wake(a0);

            *state = 0u;
            a0 = coex_schm_wakeup_flag_get(a0);
            if (a0 != 0u)
                a0 = coex_schm_process_in_active(a0);
        }
    }

    if (event == 2u) {
        if (*state != 2u) {
            a0 = rw_schedule(a0);
            a0 = ((a0_call_t)r_plf_funcs_p[61])(a0);
            if (*(const volatile uint8_t *)(uintptr_t)a0 != 0u &&
                *state == 0u)
                return ble_try_turn_on_pll_track(a0);
        }
    } else if (event > 1u) {
        return ((assert_call_t)r_plf_funcs_p[2])(0u, "arch_main.c", 1416u);
    }

    return a0;
}
