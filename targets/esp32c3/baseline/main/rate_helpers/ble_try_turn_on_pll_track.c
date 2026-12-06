/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern uint32_t pll_track_state[4];
extern void bt_track_pll_cap(void);

uint32_t ble_try_turn_on_pll_track(void)
{
    typedef uint64_t (*read_clock_fn)(void);
    read_clock_fn read_clock = (read_clock_fn)r_modules_funcs_p[177];
    uint64_t clock = read_clock();

    volatile uint32_t *state = pll_track_state;
    uint32_t now = (uint32_t)clock;
    uint32_t previous = state[2];

    state[0] = now;
    state[1] = (uint32_t)(clock >> 32);

    uint32_t elapsed = (now - previous) & UINT32_C(0x0fffffff);
    if (elapsed <= UINT32_C(3200) || elapsed > UINT32_C(0x08000000))
        return 0;

    state[2] = now;
    bt_track_pll_cap();
    return 1;
}
