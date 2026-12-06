/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t hci_fc_env[];

uint32_t r_hci_fc_check_host_available_nb_acl_packets(void)
{
    if (hci_fc_env[0] == 0)
        return UINT16_MAX;

    uint32_t limit = (uint32_t)hci_fc_env[2]
                   | ((uint32_t)hci_fc_env[3] << 8);
    uint32_t outstanding = (uint32_t)hci_fc_env[6]
                         | ((uint32_t)hci_fc_env[7] << 8);

    return outstanding < limit ? limit - outstanding : 0u;
}
