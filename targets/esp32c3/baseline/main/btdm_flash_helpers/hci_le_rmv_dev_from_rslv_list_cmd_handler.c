/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *volatile p_llm_env;

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint32_t status);
extern uint32_t r_llm_is_non_con_act_ongoing_check(void);
extern uint32_t r_lld_res_list_rem_hack(const uint8_t *address,
                                       uint32_t address_type);
extern uint32_t lld_ral_valid_count(void);
extern void r_ke_timer_clear(uint16_t timer_id, uint16_t task_id);

int hci_le_rmv_dev_from_rslv_list_cmd_handler(const void *param,
                                              uint16_t opcode)
{
    const uint8_t *cmd = param;
    uint32_t address_type = cmd[0];
    uint32_t status;

    if (address_type > 1u) {
        status = 0x12u;
        r_ble_log_internal_x1(UINT32_C(0x802e01d4),
                              (address_type << 8) | status);
    } else if (p_llm_env[198] != 0 &&
               r_llm_is_non_con_act_ongoing_check() != 0) {
        uint32_t resolution_enabled = p_llm_env[198];

        status = 0x0cu;
        r_ble_log_internal_x1(UINT32_C(0x802e01d5),
                              (resolution_enabled << 8) | status);
    } else {
        status = r_lld_res_list_rem_hack(cmd + 1, cmd[0]);
        if (status == 0 && lld_ral_valid_count() == 0)
            r_ke_timer_clear(6, 0);
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
