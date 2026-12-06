/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_ble_st_group_map[];
extern uint8_t coex_hook_st_group_to_coex_schm_st_tab[];

uint32_t coex_hook_check_coex_schm_st(uint32_t state)
{
    for (unsigned int group = 0; group < 5; ++group) {
        if (coex_hook_st_group_to_coex_schm_st_tab[group] == state) {
            unsigned int offset = 2u * group;
            uint32_t entry = (uint32_t)s_ble_st_group_map[offset]
                           | ((uint32_t)s_ble_st_group_map[offset + 1u] << 8);
            if (entry != 0)
                return 1;
        }
    }

    return 0;
}
