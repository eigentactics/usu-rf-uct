/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_hook_act_id_map[2];
extern uint8_t coex_hook_wifi_sleep_flag[18];

uint32_t coex_hook_check_wifi_sleep(void)
{
    uint32_t map = (uint32_t)coex_hook_act_id_map[0]
                 | ((uint32_t)coex_hook_act_id_map[1] << 8);

    if ((map & (map - 1u)) != 0u)
        return 1u;

    for (unsigned int i = 0; i < 18; i += 2) {
        if (coex_hook_wifi_sleep_flag[i] == 1u) {
            uint32_t flag = coex_hook_wifi_sleep_flag[i + 1];
            if (flag != 0u)
                return flag;
        }
    }

    return 0u;
}
