/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frm_refresh_ind_v9;
extern uint32_t bt_error_reset;

extern uint32_t rw_bt_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_bt_v9_get_clkn(uint32_t);
extern void rw_bt_v9_set_rawstp_et(uint32_t, uint32_t);
extern uint32_t rw_bt_v9_kick_start(uint32_t);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t rw_bt_v9_frm_refresh_only(uint32_t event, uint32_t clear_flags)
{
    uint32_t result = event;

    if ((*word_at(0x60031414u) & 0x20u) != 0u) {
        *word_at(0x60031418u) |= 0x20u;
        uint32_t status_result = rw_bt_v9_set_status_et(event, 0u);

        if (clear_flags != 0u) {
            *word_at(0x3fcd0300u) &= 0xffff7fffu;
            *word_at(0x3fcd0320u) &= 0xffff7fffu;
        }

        *(volatile uint32_t *)&frm_refresh_ind_v9 = 1u;
        uint32_t clock = rw_bt_v9_get_clkn(status_result);
        rw_bt_v9_set_rawstp_et(0x3fcd0100u, (clock + 2u) & 0x0fffffffu);
        result = rw_bt_v9_kick_start(0u);
    }

    if (*(volatile uint32_t *)&bt_error_reset != 0u) {
        *(volatile uint32_t *)&bt_error_reset = 0u;
        uint32_t status_result = rw_bt_v9_set_status_et(event, 0u);
        uint32_t clock = rw_bt_v9_get_clkn(status_result);
        rw_bt_v9_set_rawstp_et(0x3fcd0100u, (clock + 2u) & 0x0fffffffu);
        return rw_bt_v9_kick_start(0u);
    }

    return result;
}
