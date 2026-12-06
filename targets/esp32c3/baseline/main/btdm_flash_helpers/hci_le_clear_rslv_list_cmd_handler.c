/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *volatile p_llm_env;

extern int r_llm_is_non_con_act_ongoing_check(void);
extern void r_lld_res_list_clear_hack(void);
extern int lld_ral_valid_count(void);
extern void r_ke_timer_clear(uint16_t timer_id, uint16_t task_id);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);

int hci_le_clear_rslv_list_cmd_handler(const void *param, uint16_t opcode)
{
    uint8_t status = 0;
    (void)param;

    if (p_llm_env[198] != 0 && r_llm_is_non_con_act_ongoing_check() != 0) {
        uint32_t flag = p_llm_env[198];

        status = 12;
        r_ble_log_internal_x1(UINT32_C(0x802e01d0), (flag << 8) | status);
    } else {
        r_lld_res_list_clear_hack();
        if (lld_ral_valid_count() == 0)
            r_ke_timer_clear(6, 0);
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
