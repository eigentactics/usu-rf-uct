/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_direct_adv_use_peer_rpa_addr;

uint32_t r_lld_adv_direct_adv_use_rpa_addr_state_get(void)
{
    return (uint32_t)g_direct_adv_use_peer_rpa_addr;
}
