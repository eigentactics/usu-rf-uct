/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;

uint32_t hci_le_wr_suggted_dft_data_len_cmd_handler(uint32_t params_addr,
                                                   uint32_t opcode)
{
    const uint16_t *params = (const uint16_t *)(uintptr_t)params_addr;
    uint16_t tx_octets = params[0];
    uint32_t status = 0x12u;

    if ((uint16_t)(tx_octets - 27u) <= 224u) {
        uint16_t tx_time = params[1];

        if ((uint16_t)(tx_time - 328u) <= 0x4148u) {
            unsigned char *env = p_llm_env;
            *(uint16_t *)(env + 156) = tx_octets;
            *(uint16_t *)(env + 158) = tx_time;
            status = 0u;
        }
    }

    typedef void (*complete_fn)(uint32_t, uint32_t);
    ((complete_fn)r_ip_funcs_p[1208u / 4u])(opcode, status);
    return 0u;
}
