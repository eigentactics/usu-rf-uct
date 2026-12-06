/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hal_mac_set_rxq_policy(uint32_t, uint32_t);

uint8_t ic_set_rx_policy_ubssid_check(uint32_t index, uint32_t policy)
{
    if (index > 3u)
        return 0;

    (void)hal_mac_set_rxq_policy(index, policy);
    return 1;
}
