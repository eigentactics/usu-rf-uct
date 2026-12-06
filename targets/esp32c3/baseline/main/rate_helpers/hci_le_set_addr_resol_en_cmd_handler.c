/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void *p_llm_env;

uint32_t hci_le_set_addr_resol_en_cmd_handler(uint32_t param_addr,
                                             uint32_t opcode)
{
    uint32_t status;

    if (((uint32_t (*)(uint32_t, uint32_t))r_ip_funcs_p[321])
            (param_addr, opcode) != 0) {
        status = 12;
    } else {
        uint8_t enable = *(const uint8_t *)(uintptr_t)param_addr;

        if (enable > 1u) {
            status = 18;
        } else {
            ((uint8_t *)p_llm_env)[198] = enable & 1u;
            status = 0;
        }
    }

    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[302])(opcode, status);
    return 0;
}
