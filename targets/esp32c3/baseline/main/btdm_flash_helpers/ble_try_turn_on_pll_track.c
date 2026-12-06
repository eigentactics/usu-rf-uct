/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Bind this reference to arch_main.o's existing .LANCHOR0 storage.
 * If the replacement is linked as a separate object, expose that local
 * symbol at link time rather than allocating a second copy of the state.
 */
extern volatile uint32_t pll_track_state[3] __asm__("w59_arch_main_LANCHOR0");

/*
 * These declarations describe the RV32 register interface: the time
 * getter returns the low word in a0 and the high word in a1. The PLL
 * call site sets a0 to zero and leaves the returned high word in a1.
 */
extern uint64_t r_rwip_time_get(void);
extern void track_pll_regs(uint32_t, uint32_t) __asm__("bt_track_pll_cap");

int ble_try_turn_on_pll_track(void)
{
    const uint64_t now = r_rwip_time_get();
    const uint32_t low = (uint32_t)now;
    const uint32_t high = (uint32_t)(now >> 32);
    const uint32_t previous = pll_track_state[2];

    pll_track_state[0] = low;
    pll_track_state[1] = high;

    const uint32_t elapsed = (low - previous) & UINT32_C(0x0fffffff);
    if (elapsed <= UINT32_C(0x0c80) || elapsed > UINT32_C(0x08000000))
        return 0;

    pll_track_state[2] = low;
    track_pll_regs(0, high);
    return 1;
}
