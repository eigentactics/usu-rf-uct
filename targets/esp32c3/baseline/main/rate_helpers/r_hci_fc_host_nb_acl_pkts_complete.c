/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_fc_env[];

typedef uint16_t hci_fc_u16 __attribute__((__may_alias__));

uint32_t r_hci_fc_host_nb_acl_pkts_complete(uint32_t completed)
{
    hci_fc_u16 *const pending = (hci_fc_u16 *)(hci_fc_env + 6);
    const uint32_t count = *pending;

    *pending = (uint16_t)(completed < count ? count - completed : 0u);
    return completed;
}
