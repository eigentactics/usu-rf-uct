/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint8_t *volatile llc_env[];
extern const volatile uint16_t sdk_cfg_priv_opts[];

extern const volatile uint8_t *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_llc_cmd_stat_send(uint32_t link_id, uint32_t opcode,
                               uint32_t status);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_ke_msg_send(void *msg);

/* Only the callback's address is used here. */
extern void r_llc_disconnect_proc_err_cb(void);
typedef void (*disconnect_err_cb_t)(void);

int hci_disconnect_cmd_handler(uint32_t link_id, const void *cmd,
                               uint32_t opcode)
{
    volatile uint8_t *saved_env = llc_env[link_id];
    const volatile uint8_t *opts = r_sdk_config_get_opts();
    volatile uint8_t *current_env;
    uint32_t packed_link = link_id << 8;
    uint32_t status = 0;

    if (link_id >= opts[13] ||
        (current_env = llc_env[link_id]) == 0 ||
        (current_env[68] & 3u) == 3u) {
        if ((sdk_cfg_priv_opts[7] & 0x40u) == 0) {
            r_ble_log_internal_x1(0x802f0096u, packed_link | 12u);
            status = 12;
        }
    } else {
        uint32_t flags = saved_env[69];

        if ((flags & 1u) != 0) {
            r_ble_log_internal_x1(0x802f0097u,
                                  (flags << 16) | packed_link | 58u);
            status = 58;
        } else {
            uint32_t task = packed_link | 1u;
            void *msg = r_ke_msg_alloc(264u, task, task, 12u);
            volatile uint8_t *bytes = msg;

            bytes[4] = 1;
            r_llc_proc_state_set(msg, link_id, 0);
            *(volatile disconnect_err_cb_t *)msg = r_llc_disconnect_proc_err_cb;

            uint8_t reason = ((const volatile uint8_t *)cmd)[2];
            bytes[8] = reason;
            bytes[9] = reason == 19u ? 22u : reason;
            r_ke_msg_send(msg);

            saved_env[69] = (uint8_t)(saved_env[69] | 1u);
        }
    }

    r_llc_cmd_stat_send(link_id, opcode, status);
    return 0;
}
