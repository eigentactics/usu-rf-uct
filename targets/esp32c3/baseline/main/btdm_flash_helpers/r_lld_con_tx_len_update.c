/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *lld_con_env[];
extern uint8_t rwip_prog_delay;
extern const uint16_t fixed_tx_time[];
extern const uint16_t byte_tx_time[];

extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t packed,
                                     uint32_t tx_len);

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint32_t r_lld_con_tx_len_update(uint32_t link_id, uint32_t tx_rate,
                                uint32_t interval)
{
    unsigned char *env = lld_con_env[link_id];
    uint32_t delay = rwip_prog_delay;
    uint32_t current_rate = env[147];
    uint32_t current_fixed = fixed_tx_time[current_rate];
    uint32_t max_time = load_u16(env + 136);
    uint32_t max_len = env[134];

    uint32_t budget = ((interval - delay) * UINT32_C(625)
                       - UINT32_C(1875)) >> 1;
    budget -= UINT32_C(150) + current_fixed;
    if (budget > max_time)
        budget = max_time;

    budget -= fixed_tx_time[tx_rate];
    uint32_t per_byte = byte_tx_time[tx_rate];
    if ((load_u16(env + 132) & UINT32_C(64)) != 0)
        budget -= per_byte << 2;

    /* RV32 DIVU returns all ones when the divisor is zero. */
    uint32_t tx_len = per_byte != 0 ? budget / per_byte : UINT32_MAX;
    if (tx_len > max_len)
        tx_len = max_len;

    uint32_t packed = (tx_rate << 24) | (link_id << 16) | interval;
    env[140] = (uint8_t)tx_len;
    return r_ble_log_internal_x2(UINT32_C(0x40a30109), packed, tx_len);
}
