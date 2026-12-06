/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

uint32_t hci_le_set_dft_phy_cmd_handler(uint32_t param, uint32_t opcode)
{
    const uint8_t *cmd = (const uint8_t *)(uintptr_t)param;
    const uint8_t all_phys = cmd[0];
    const int tx_any = (all_phys & 1u) != 0;
    const int rx_any = (all_phys & 2u) != 0;
    uint32_t status;

    if ((!rx_any && cmd[2] == 0) || (!tx_any && cmd[1] == 0)) {
        status = 0x12u;
    } else if ((!rx_any && cmd[2] > 7u) || (!tx_any && cmd[1] > 7u)) {
        status = 0x11u;
    } else {
        uint8_t *env = (uint8_t *)p_llm_env;
        env[163] = rx_any ? 7u : cmd[2];
        env[162] = tx_any ? 7u : cmd[1];
        status = 0;
    }

    typedef void (*cmd_complete_fn)(uint32_t, uint32_t);
    ((cmd_complete_fn)r_ip_funcs_p[302])(opcode, status);
    return 0;
}
