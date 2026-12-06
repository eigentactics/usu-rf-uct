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
extern int phy_printf(const char *, ...);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t rw_le_pq_dtm_txevt_refresh(uint32_t control, uint32_t unused,
                                   uint32_t advance_channel)
{
    (void)unused;

    *word_at(0x3fcd0300u) &= 0xffff7fffu;
    *word_at(0x3fcd0320u) &= 0xffff7fffu;

    if ((*word_at(0x60031014u) & 0x20u) != 0u) {
        *word_at(0x60031018u) |= 0x20u;
        *word_at(control) &= 0xffffffc7u;
        evt_refresh_ind_v9 = 1u;

        uint32_t event_time = (rw_le_v9_get_clkn() + 2u) & 0x0ffffffeu;

        if (advance_channel == 1u) {
            volatile uint32_t *channel_word = word_at(0x3fcd0214u);
            uint32_t channel = (*channel_word >> 16) & 0x3fu;
            uint32_t next = channel == 39u ? 37u : channel + 1u;
            uint32_t current = *channel_word;
            *channel_word = (current & 0xffc0ffffu) | ((next & 0x3fu) << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, event_time);
        rw_le_v9_kick_start(0u);
        phy_printf("hre\n");
    }

    if (rw_le_v9_get_rxdone(0x3fcd02c0u) != 0u)
        (void)rw_le_v9_set_rxundone(0x3fcd02c0u);

    if (rw_le_v9_get_rxdone(0x3fcd02e0u) != 0u)
        return rw_le_v9_set_rxundone(0x3fcd02e0u);

    return 0u;
}
