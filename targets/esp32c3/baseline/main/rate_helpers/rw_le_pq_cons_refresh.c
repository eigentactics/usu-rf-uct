/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;
extern uint32_t ate_event_time;
extern uint32_t ate_rxsuc_time;
extern uint32_t ate_slave_time;

extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_get_rxdone(uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

static void pq_record_rx_success(uint32_t descriptor, uint32_t counter)
{
    if ((WORD_AT(descriptor) & UINT32_C(0x00ff0000)) == 0) {
        WORD_AT(counter) = WORD_AT(counter) + UINT32_C(1);

        uint32_t previous = ate_rxsuc_time;
        uint32_t now = WORD_AT(0x60035000u);
        if (now - previous > UINT32_C(2000)) {
            uint32_t sample = WORD_AT(0x60035000u);
            ate_slave_time = sample - ate_event_time;
        }
        ate_rxsuc_time = WORD_AT(0x60035000u);
    }
}

uint32_t rw_le_pq_cons_refresh(uint32_t control, uint32_t unused,
                               uint32_t counter)
{
    (void)unused;

    if ((WORD_AT(0x60031014u) & UINT32_C(0x20)) != 0) {
        WORD_AT(0x60031018u) |= UINT32_C(0x20);
        WORD_AT(control) &= UINT32_C(0xffffffc7);
        WORD_AT(0x3fcd0300u) &= UINT32_C(0xffff7fff);
        WORD_AT(0x3fcd0320u) &= UINT32_C(0xffff7fff);
        evt_refresh_ind_v9 = 1;

        uint32_t clock = rw_le_v9_get_clkn();
        rw_le_v9_set_rawstp_et(0x3fcd0100u,
                              (clock + UINT32_C(2)) & UINT32_C(0x0ffffffe));
        rw_le_v9_kick_start(0);
        ate_event_time = WORD_AT(0x60035000u);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02c0u) != 0) {
        pq_record_rx_success(0x3fcd02c0u, counter);
        (void)rw_le_v9_set_rxundone(0x3fcd02c0u);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02e0u) == 0)
        return 0;

    pq_record_rx_success(0x3fcd02e0u, counter);
    return rw_le_v9_set_rxundone(0x3fcd02e0u);
}
