/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern unsigned char *p_llm_env;
extern bool r_ke_timer_active(uint16_t timer_id, uint16_t task_id);
extern void r_ke_timer_clear(uint16_t timer_id, uint16_t task_id);
extern void r_ke_timer_set(uint16_t timer_id, uint16_t task_id, uint32_t delay);
extern void r_llm_cmd_cmp_send(uint16_t opcode, uint8_t status);
extern void r_ble_log_internal_x1(uint32_t descriptor, uint32_t argument);

int hci_le_set_rslv_priv_addr_to_cmd_handler(const void *param, uint16_t opcode)
{
    enum { timeout_offset = 196, timer_id = 6, task_id = 0 };
    const uint16_t timeout = *(const uint16_t *)param;
    uint8_t status;

    if (timeout == 0 || timeout > 0xa1b8u) {
        r_ble_log_internal_x1(UINT32_C(0x802e01d6),
                              UINT32_C(0x00120000) | timeout);
        status = 18;
    } else {
        *(uint16_t *)(p_llm_env + timeout_offset) = timeout;

        if (r_ke_timer_active(timer_id, task_id)) {
            r_ke_timer_clear(timer_id, task_id);
            const uint16_t current_timeout =
                *(const uint16_t *)(p_llm_env + timeout_offset);
            r_ke_timer_set(timer_id, task_id, (uint32_t)current_timeout * 100u);
        }

        status = 0;
    }

    r_llm_cmd_cmp_send(opcode, status);
    return 0;
}
