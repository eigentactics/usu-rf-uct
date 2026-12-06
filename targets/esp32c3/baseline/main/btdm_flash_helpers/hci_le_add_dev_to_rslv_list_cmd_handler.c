/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const volatile uint8_t *volatile p_llm_env;

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status);
extern uint32_t r_llm_is_non_con_act_ongoing_check(void);
extern uint32_t r_llm_dev_list_search(const uint8_t *address,
                                     uint32_t address_type);
extern uint32_t r_lld_res_list_add(const uint8_t *address,
                                   const uint8_t *peer_irk,
                                   const uint8_t *local_irk,
                                   uint32_t address_type,
                                   uint32_t arg4,
                                   uint32_t list_flag);

int hci_le_add_dev_to_rslv_list_cmd_handler(const uint8_t *params,
                                          uint32_t opcode)
{
    uint32_t status;
    uint32_t address_type = params[0];

    if (address_type > 1u) {
        status = 0x12u;
        r_ble_log_internal_x1(0x802e01d1u, (address_type << 8) | status);
    } else if (p_llm_env[198] != 0u &&
               r_llm_is_non_con_act_ongoing_check() != 0u) {
        uint32_t env_flag = p_llm_env[198];

        status = 0x0cu;
        r_ble_log_internal_x1(0x802e01d3u, (env_flag << 8) | status);
    } else {
        const uint8_t *address = params + 1;
        uint32_t index = r_llm_dev_list_search(address, params[0]);
        uint32_t list_flag = 0;

        if (index <= 11u)
            list_flag = (p_llm_env[45u + 10u * index] >> 1) & 1u;

        status = r_lld_res_list_add(address, params + 7, params + 23,
                                    params[0], 0u, list_flag);
        if (status != 0u)
            r_ble_log_internal_x1(0x802e01d2u, (index << 8) | status);
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
