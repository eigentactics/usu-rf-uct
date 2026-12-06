/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_pkt_record_en[];
extern void *p_lld_env;
extern uint32_t r_lld_rxdesc_check(uint32_t);
extern void lld_le_pkt_err_set(uint32_t, uint8_t);

uint32_t r_lld_rxdesc_check_hack(uint32_t descriptor)
{
    uint32_t result = r_lld_rxdesc_check(descriptor);

    if (lld_pkt_record_en[0] != 0 && result != 0) {
        const uint8_t *env = p_lld_env;
        lld_le_pkt_err_set(descriptor, env[216]);
    }

    return result;
}
