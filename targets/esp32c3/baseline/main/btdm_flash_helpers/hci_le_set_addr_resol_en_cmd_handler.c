/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *p_llm_env;

extern uint32_t r_llm_is_non_con_act_ongoing_check(void);
extern void r_ble_log_internal_x1(uint32_t log_id, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

int hci_le_set_addr_resol_en_cmd_handler(const void *param, uint16_t opcode)
{
    const uint32_t ongoing = r_llm_is_non_con_act_ongoing_check();
    const uint32_t enable = *(const volatile unsigned char *)param;
    uint8_t status;

    if (ongoing != 0u) {
        r_ble_log_internal_x1(UINT32_C(0x802e01d8), (enable << 8) | 12u);
        status = 12u;
    } else if (enable > 1u) {
        r_ble_log_internal_x1(UINT32_C(0x802e01d7), (enable << 8) | 18u);
        status = 18u;
    } else {
        p_llm_env[198] = (unsigned char)(enable & 1u);
        status = 0u;
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
