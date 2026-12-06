/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*osi_hook_t)(void);
typedef void (*tx_len_hook_t)(uint32_t, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t r_lld_con_tx_len_update_for_intv(uint32_t link_id, uint32_t interval)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    uint32_t env_addr = load_le32(lld_con_env + (link_id << 2));
    uint32_t result = 12;

    if (env_addr != 0) {
        const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
        uint32_t current_interval = load_le32(env + 100);
        uint32_t scaled_interval = interval << 2;

        result = 0;
        if (scaled_interval < current_interval) {
            uint32_t rate = env[148];
            if (rate > 1)
                ((tx_len_hook_t)r_ip_funcs_p[241])(link_id, rate,
                                                  scaled_interval);
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return result;
}
