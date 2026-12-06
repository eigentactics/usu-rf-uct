/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t max_data_tx_time[];

typedef uint16_t halfword_t __attribute__((__may_alias__));

uint32_t r_lld_con_evt_max_eff_time_cal(uint32_t arg)
{
    if (arg != 0) {
        volatile uint8_t *env = (volatile uint8_t *)(uintptr_t)arg;
        volatile halfword_t *time136 = (volatile halfword_t *)(env + 136);
        volatile halfword_t *time138 = (volatile halfword_t *)(env + 138);
        const volatile halfword_t *limits =
            (const volatile halfword_t *)max_data_tx_time;

        uint16_t limit = limits[env[148]];
        uint16_t current = *time136;
        *time136 = current < limit ? current : limit;

        limit = limits[env[147]];
        current = *time138;
        *time138 = current < limit ? current : limit;
    }

    return arg;
}
