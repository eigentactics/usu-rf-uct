/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t rwip_prog_delay[];
extern uint8_t fixed_tx_time[];
extern uint8_t byte_tx_time[];

static inline uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t r_lld_con_tx_len_update(uint32_t link_id, uint32_t rate,
                                uint32_t interval)
{
    uint8_t *env = (uint8_t *)(uintptr_t)
        load_le32(lld_con_env + (link_id << 2));
    uint32_t delay = rwip_prog_delay[0];
    uint32_t current_fixed = load_le16(fixed_tx_time + ((uint32_t)env[147] << 1));
    uint32_t max_time = load_le16(env + 136);
    uint32_t max_len = env[134];

    uint32_t budget = ((interval - delay) * 625u - 1875u) >> 1;
    budget -= 150u + current_fixed;
    if (budget > max_time)
        budget = max_time;

    uint32_t rate_offset = rate << 1;
    budget -= load_le16(fixed_tx_time + rate_offset);
    uint32_t per_byte = load_le16(byte_tx_time + rate_offset);
    if (load_le16(env + 132) & 64u)
        budget -= per_byte << 2;

    uint32_t len = per_byte ? budget / per_byte : UINT32_MAX;
    if (len > max_len)
        len = max_len;
    env[140] = (uint8_t)len;

    return current_fixed;
}
