/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest,
                            uint32_t src, uint32_t length);
extern uint32_t r_hci_send_2_host(void *param);
extern uint32_t r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern volatile const uint16_t sdk_cfg_priv_opts[];

uint32_t r_llm_cmd_cmp_send(uint32_t opcode, uint32_t status)
{
    uint8_t *param = r_ke_msg_alloc(0x1101u, 0u, opcode, 1u);

    /* The configuration halfword is at byte offset 0x0e. */
    if (sdk_cfg_priv_opts[7] != 0u && status == 0xfeu)
        status = 0u;

    *param = (uint8_t)status;
    uint32_t send_result = r_hci_send_2_host(param);

    /* Preserve the a0 value from the last external call on each path. */
    if (status == 0u)
        return send_result;

    return r_ble_log_internal_x1(0x806e0171u, (status << 16) | opcode);
}
