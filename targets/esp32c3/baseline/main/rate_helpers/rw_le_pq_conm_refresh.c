/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_get_rxdone(uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t rw_le_pq_conm_refresh(uint32_t control_address, uint32_t unused,
                              uint32_t count_address)
{
    const uint32_t rx0 = UINT32_C(0x3fcd02c0);
    const uint32_t rx1 = UINT32_C(0x3fcd02e0);
    volatile uint32_t *const count = word_at(count_address);

    (void)unused;

    if ((*word_at(UINT32_C(0x60031014)) & UINT32_C(0x20)) != 0) {
        *word_at(UINT32_C(0x60031018)) |= UINT32_C(0x20);
        *word_at(control_address) &= ~UINT32_C(0x38);
        evt_refresh_ind_v9 = 1;

        uint32_t clock = rw_le_v9_get_clkn();
        rw_le_v9_set_rawstp_et(UINT32_C(0x3fcd0100),
                              (clock + UINT32_C(2)) & UINT32_C(0x0ffffffe));
        rw_le_v9_kick_start(0);
    }

    if (rw_le_v9_get_rxdone(rx0) != 0) {
        if ((*word_at(rx0) & UINT32_C(0x00ff0000)) == 0)
            *count += UINT32_C(1);
        (void)rw_le_v9_set_rxundone(rx0);
    }

    if (rw_le_v9_get_rxdone(rx1) == 0)
        return 0;

    if ((*word_at(rx1) & UINT32_C(0x00ff0000)) == 0)
        *count += UINT32_C(1);

    return rw_le_v9_set_rxundone(rx1);
}
