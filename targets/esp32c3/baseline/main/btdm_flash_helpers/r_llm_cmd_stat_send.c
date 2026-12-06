/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* These declarations model the register-level ABI of the linked archive. */
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest_id,
                            uint32_t src_id, uint32_t param_len);
extern uint32_t r_hci_send_2_host(void *param);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);

uint32_t r_llm_cmd_stat_send(uint32_t opcode, uint32_t status)
{
    uint8_t *param = r_ke_msg_alloc(UINT32_C(0x1102), 0, opcode, 1);
    *param = (uint8_t)status;

    uint32_t result = r_hci_send_2_host(param);
    if (status != 0) {
        return r_ble_log_internal_x1(UINT32_C(0x806e0172),
                                     (status << 16) | opcode);
    }
    return result;
}
