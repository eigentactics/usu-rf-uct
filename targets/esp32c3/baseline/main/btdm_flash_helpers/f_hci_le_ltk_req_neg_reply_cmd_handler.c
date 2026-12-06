/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *llc_env[];

extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t slot);
extern unsigned char *r_llc_proc_get(uint32_t link_id, uint32_t slot);
extern uint32_t r_llc_proc_state_get(const unsigned char *proc);
extern void r_llc_proc_unreg(uint32_t link_id, uint32_t slot);
extern void r_llc_init_term_proc(uint32_t link_id, uint32_t reason);
extern void r_llc_rem_encrypt_proc_continue_eco(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t reason);
extern void r_llc_cmd_cmp_send(uint32_t link_id, uint32_t opcode,
                               uint32_t status);

int f_hci_le_ltk_req_neg_reply_cmd_handler(uint32_t link_id,
                                          const void *unused,
                                          uint32_t opcode)
{
    (void)unused;

    const unsigned char *opts = r_sdk_config_get_opts();
    const uint32_t log_value = (link_id << 8) | UINT32_C(12);
    uint32_t status = 12;
    unsigned char *env;

    if (link_id >= opts[13] ||
        (env = llc_env[link_id]) == 0 ||
        (env[68] & 3u) == 3u) {
        r_ble_log_internal_x1(UINT32_C(0x800300a7), log_value);
    } else if (r_llc_proc_id_get(link_id, 1) != 3) {
        uint32_t id = r_llc_proc_id_get(link_id, 1);
        r_ble_log_internal_x1(UINT32_C(0x800300a9),
                              log_value | (id << 16));
    } else {
        unsigned char *proc = r_llc_proc_get(link_id, 1);

        if (r_llc_proc_state_get(proc) != 14) {
            uint32_t state = r_llc_proc_state_get(proc);
            r_ble_log_internal_x1(UINT32_C(0x800300a8),
                                  log_value | (state << 16));
        } else {
            if (proc[58] != 0) {
                uint16_t flags;

                r_llc_proc_unreg(link_id, 1);
                env = llc_env[link_id];
                memcpy(&flags, env + 66, sizeof flags);
                flags = (uint16_t)(flags & UINT16_C(0xfdff));
                memcpy(env + 66, &flags, sizeof flags);
                r_llc_init_term_proc(link_id, 6);
            } else {
                r_llc_rem_encrypt_proc_continue_eco(link_id, 14, 6);
            }
            status = 0;
        }
    }

    r_llc_cmd_cmp_send(link_id, opcode, status);
    return 0;
}
