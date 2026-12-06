/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern const uint8_t *r_sdk_config_get_opts(void);
extern const volatile uint8_t *volatile llc_env[];

extern void r_llc_hci_enc_evt_send(uint32_t link_id, uint32_t status,
                                   uint32_t enabled);
extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t slot);
extern void r_llc_proc_reg(uint32_t link_id, uint32_t slot, void *procedure);
extern void r_llc_loc_encrypt_proc_continue(uint32_t link_id, uint32_t state,
                                           uint32_t status);

int f_llc_op_encrypt_ind_handler(uint32_t msg_id, void *param,
                                uint32_t dest_id, uint32_t src_id)
{
    (void)msg_id;
    (void)src_id;

    const uint32_t link_id = dest_id >> 8;
    const volatile uint8_t *opts = r_sdk_config_get_opts();

    if (link_id < opts[13]) {
        const volatile uint8_t *env = llc_env[link_id];

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (r_llc_proc_id_get(link_id, 0) != 0)
                return 2;

            r_llc_proc_reg(link_id, 0, param);
            r_llc_loc_encrypt_proc_continue(link_id, 0, 0);
            return 1;
        }
    }

    const volatile uint8_t *env = llc_env[link_id];
    r_llc_hci_enc_evt_send(link_id, env[70], 0);
    return 0;
}
