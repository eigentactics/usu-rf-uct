/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_direct_adv_use_peer_rpa_addr;

uint32_t r_lld_adv_direct_adv_use_rpa_addr_state_set(uint32_t state)
{
    g_direct_adv_use_peer_rpa_addr = (uint8_t)state;
    return state;
}
