/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t byte_tx_time[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*osi_hook_t)(void);
typedef void (*tx_len_hook_t)(uint32_t, uint32_t, uint32_t);

static uint32_t read_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t read_le32(const uint8_t *p)
{
    return read_le16(p) | (read_le16(p + 2) << 16);
}

uint32_t r_lld_con_tx_len_update_for_rate(uint32_t link_id, uint32_t rate)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    const uint8_t *env =
        (const uint8_t *)(uintptr_t)read_le32(lld_con_env + 4u * link_id);
    uint32_t status = 12;

    if (env != 0) {
        uint32_t current_rate = env[148];
        status = 0;

        if (rate == 4u) {
            ((tx_len_hook_t)r_ip_funcs_p[241])(
                link_id, current_rate, read_le32(env + 100));
        } else {
            uint32_t requested_time = read_le16(byte_tx_time + 2u * rate);
            uint32_t current_time = read_le16(byte_tx_time + 2u * current_rate);

            if (requested_time > current_time) {
                ((tx_len_hook_t)r_ip_funcs_p[241])(
                    link_id, rate, read_le32(env + 100));
            }
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return status;
}
