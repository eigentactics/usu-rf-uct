/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*llc_proc_err_cb_t)(uint8_t, uint8_t, void *);

extern unsigned char *volatile llc_env[];
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t id, uint32_t value);
extern void r_llc_cmd_stat_send(uint8_t link_id, uint16_t opcode,
                               uint8_t status);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                           uint16_t size);
extern void r_llc_proc_state_set(void *proc, uint8_t link_id, uint8_t state);
extern void r_ke_msg_send(void *msg);
extern void r_llc_feats_exch_proc_err_cb(uint8_t link_id, uint8_t error_type,
                                        void *param);

int hci_le_rd_rem_feats_cmd_handler(uint8_t link_id, const void *param,
                                    uint16_t opcode)
{
    unsigned char *volatile *slot = &llc_env[link_id];
    unsigned char *saved_env = *slot;
    const unsigned char *opts;
    const unsigned char *current_env;
    uint32_t link_bits = (uint32_t)link_id << 8;
    uint8_t status;

    (void)param;

    opts = r_sdk_config_get_opts();
    if (link_id >= opts[13] ||
        (current_env = *slot) == 0 ||
        (current_env[68] & 3u) == 3u) {
        r_ble_log_internal_x1(0x800300abu, link_bits | 12u);
        status = 12;
        goto send_status;
    }

    uint8_t pending = saved_env[69];
    if ((pending & 4u) != 0) {
        r_ble_log_internal_x1(0x800300acu,
                              ((uint32_t)pending << 16) | link_bits | 58u);
        status = 58;
        goto send_status;
    }

    opts = r_sdk_config_get_opts();
    if (link_id >= opts[13] ||
        (current_env = *slot) == 0 ||
        (current_env[48] & 8u) == 0) {
        uint32_t features = (uint32_t)saved_env[66] |
                            ((uint32_t)saved_env[67] << 8);
        if ((features & 0x81u) == 0) {
            r_ble_log_internal_x1(0x800300adu,
                                  ((uint32_t)link_id << 24) |
                                  0x001a0000u | features);
            status = 26;
            goto send_status;
        }
    }

    uint16_t task = (uint16_t)(link_bits | 1u);
    void *msg = r_ke_msg_alloc(263, task, task, 12);
    volatile unsigned char *bytes = msg;

    bytes[4] = 4;
    r_llc_proc_state_set(msg, link_id, 0);
    bytes[8] = 1;
    *(volatile llc_proc_err_cb_t *)msg = r_llc_feats_exch_proc_err_cb;
    r_ke_msg_send(msg);
    saved_env[69] |= 4u;
    status = 0;

send_status:
    r_llc_cmd_stat_send(link_id, opcode, status);
    return 0;
}
