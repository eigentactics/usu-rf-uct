/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const unsigned char *r_sdk_config_get_opts(void);
extern unsigned char *llc_env[];

extern void r_llc_cmd_cmp_send(uint32_t link_id, uint32_t opcode,
                               uint32_t status);
extern void *r_llc_proc_get(uint32_t link_id, uint32_t proc_slot);
extern void r_llc_rem_con_upd_proc_continue_hack(uint32_t link_id,
                                                uint32_t state,
                                                uint32_t reason);
extern void r_ble_log_internal_x2(uint32_t tag, uintptr_t arg1,
                                  uint32_t arg2);

int hci_le_rem_con_param_req_neg_reply_cmd_handler(
    uint32_t link_id, const void *param, uint32_t opcode)
{
    const unsigned char *cmd = param;
    const unsigned char *opts = r_sdk_config_get_opts();
    uint32_t status = 12;

    if (link_id < opts[13]) {
        const unsigned char *env = llc_env[link_id];

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (cmd[2] != 59u) {
                status = 18;
            } else if (r_llc_proc_get(link_id, 1) != 0) {
                r_llc_rem_con_upd_proc_continue_hack(link_id, 8, cmd[2]);
                status = 0;
            }
        }
    }

    r_llc_cmd_cmp_send(link_id, opcode, status);

    if (status != 0) {
        void *proc = r_llc_proc_get(link_id, 1);
        uint32_t detail = ((uint32_t)cmd[2] << 16) | (link_id << 8) | status;

        r_ble_log_internal_x2(UINT32_C(0x802f0091), (uintptr_t)proc, detail);
    }

    return 0;
}
