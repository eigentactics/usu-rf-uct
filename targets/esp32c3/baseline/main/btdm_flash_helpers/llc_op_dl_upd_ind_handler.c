/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *volatile llc_env[];

extern const void *r_sdk_config_get_opts(void);
extern void r_llc_hci_dl_upd_info_send(uint8_t link_id, uint8_t info,
                                      uint16_t tx_octets, uint16_t tx_time,
                                      uint16_t rx_octets, uint16_t rx_time);
extern uint32_t r_llc_proc_id_get(uint8_t link_id, uint8_t slot);
extern void r_llc_proc_reg(uint8_t link_id, uint8_t slot, void *procedure);
extern void r_llc_loc_dl_upd_proc_continue(uint8_t link_id, uint8_t status);

int llc_op_dl_upd_ind_handler(uint16_t msg_id, void *param,
                             uint16_t dest_id, uint16_t src_id)
{
    (void)msg_id;
    (void)src_id;

    uint8_t link_id = (uint8_t)(dest_id >> 8);
    const volatile uint8_t *opts = r_sdk_config_get_opts();

    if (link_id < opts[13]) {
        const volatile uint8_t *env = llc_env[link_id];

        if (env != 0 && (env[68] & 3u) != 3u) {
            if (r_llc_proc_id_get(link_id, 0) != 0)
                return 2;

            r_llc_proc_reg(link_id, 0, param);
            r_llc_loc_dl_upd_proc_continue(link_id, 0);
            return 1;
        }
    }

    if (((const volatile uint8_t *)param)[16] != 0) {
        const volatile uint8_t *env = llc_env[link_id];
        r_llc_hci_dl_upd_info_send(link_id, env[70], 0, 0, 0, 0);
    }

    return 0;
}
