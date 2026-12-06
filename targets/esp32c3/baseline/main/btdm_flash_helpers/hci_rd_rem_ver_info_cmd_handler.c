/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t *volatile llc_env[];

extern const uint8_t *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_llc_cmd_stat_send(uint8_t link_id, uint16_t opcode,
                               uint8_t status);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                            uint16_t param_len);
extern void r_llc_proc_state_set(void *proc, uint8_t link_id, uint8_t state);
extern void r_llc_ver_proc_err_cb(void);
extern void r_ke_msg_send(void *param);

struct version_proc_msg {
    void (*error_cb)(void);
    uint8_t proc_id;
    uint8_t reserved[3];
    uint8_t host_requested;
};

_Static_assert(offsetof(struct version_proc_msg, proc_id) == 4,
               "Unexpected procedure ID offset");
_Static_assert(offsetof(struct version_proc_msg, host_requested) == 8,
               "Unexpected host request flag offset");

int hci_rd_rem_ver_info_cmd_handler(uint8_t link_id, const void *cmd,
                                  uint16_t opcode)
{
    (void)cmd;

    uint8_t *volatile *slot = &llc_env[link_id];
    volatile uint8_t *saved_env = *slot;
    const volatile uint8_t *opts = r_sdk_config_get_opts();
    uint32_t link_bits = (uint32_t)link_id << 8;
    volatile uint8_t *current_env;
    uint8_t status;

    if (link_id >= opts[13] ||
        (current_env = *slot) == NULL ||
        (current_env[68] & 3u) == 3u) {
        r_ble_log_internal_x1(UINT32_C(0x800300c7), link_bits | 12u);
        status = 12;
    } else {
        uint8_t flags = saved_env[69];

        if ((flags & 2u) != 0) {
            r_ble_log_internal_x1(UINT32_C(0x800300c8),
                                  ((uint32_t)flags << 16) | link_bits | 58u);
            status = 58;
        } else {
            uint16_t task = (uint16_t)(link_bits | 1u);
            void *param = r_ke_msg_alloc(262, task, task, 12);
            volatile struct version_proc_msg *msg = param;

            msg->proc_id = 2;
            r_llc_proc_state_set(param, link_id, 0);
            msg->error_cb = r_llc_ver_proc_err_cb;
            msg->host_requested = 1;
            r_ke_msg_send(param);
            saved_env[69] |= 2u;
            status = 0;
        }
    }

    r_llc_cmd_stat_send(link_id, opcode, status);
    return 0;
}
