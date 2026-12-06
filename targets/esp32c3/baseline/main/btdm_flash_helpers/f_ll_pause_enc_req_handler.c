/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*llc_proc_err_cb_t)(uint8_t link_id, uint8_t error_type,
                                  void *param);

extern void *llc_env[];

extern void r_ble_log_internal_x1(uint32_t code, uint32_t arg);
extern uint32_t r_llc_proc_id_get(uint32_t link_id, uint32_t slot);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                            uint32_t size);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_llc_rem_encrypt_proc_err_cb(uint8_t link_id, uint8_t error_type,
                                         void *param);
extern void r_llc_proc_reg(uint32_t link_id, uint32_t slot, void *proc);
extern void r_llc_rem_encrypt_proc_continue_eco(uint32_t link_id,
                                                uint32_t state,
                                                uint32_t status);

uint32_t f_ll_pause_enc_req_handler(uint32_t link_id)
{
    const unsigned char *env = llc_env[link_id];
    uint16_t flags;
    memcpy(&flags, env + 66, sizeof flags);

    if ((flags & 1u) != 0) {
        r_ble_log_internal_x1(0x604f009fu, link_id);
        return 36;
    }

    if (r_llc_proc_id_get(link_id, 1) != 0) {
        uint32_t proc_id = r_llc_proc_id_get(link_id, 1);
        r_ble_log_internal_x1(0x604f00a0u, (proc_id << 8) | link_id);
        return 36;
    }

    unsigned char *proc = r_ke_msg_alloc(265, 1, 1, 60);
    proc[4] = 3;
    r_llc_proc_state_set(proc, link_id, 10);

    llc_proc_err_cb_t err_cb = r_llc_rem_encrypt_proc_err_cb;
    memcpy(proc, &err_cb, sizeof err_cb);
    proc[58] = 1;

    r_llc_proc_reg(link_id, 1, proc);
    r_llc_rem_encrypt_proc_continue_eco(link_id, 10, 0);
    return 0;
}
