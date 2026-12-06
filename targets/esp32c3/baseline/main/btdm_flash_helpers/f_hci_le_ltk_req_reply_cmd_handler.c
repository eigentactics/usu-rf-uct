/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern unsigned char *llc_env[];

extern const unsigned char *r_sdk_config_get_opts(void);
extern uint8_t r_llc_proc_id_get(uint8_t link_id, uint8_t proc_slot);
extern void *r_llc_proc_get(uint8_t link_id, uint8_t proc_slot);
extern uint8_t r_llc_proc_state_get(const void *proc);
extern void r_llc_rem_encrypt_proc_continue_eco(uint8_t link_id,
                                               uint8_t state,
                                               uint8_t status);
extern void r_llc_cmd_cmp_send(uint8_t link_id, uint16_t opcode,
                               uint8_t status);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

/* Preserve the external memcpy call even when builtins are enabled. */
extern void *ltk_reply_memcpy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

int f_hci_le_ltk_req_reply_cmd_handler(uint8_t link_id, const void *param,
                                      uint16_t opcode)
{
    const unsigned char *opts = r_sdk_config_get_opts();
    const uint32_t log_base = ((uint32_t)link_id << 8) | UINT32_C(12);
    uint8_t status = 12;

    if (link_id >= opts[13] ||
        llc_env[link_id] == NULL ||
        (llc_env[link_id][68] & 3u) == 3u) {
        r_ble_log_internal_x1(UINT32_C(0x800300a4), log_base);
    } else if (r_llc_proc_id_get(link_id, 1) != 3) {
        uint32_t proc_id = r_llc_proc_id_get(link_id, 1);
        r_ble_log_internal_x1(UINT32_C(0x800300a6),
                              log_base | (proc_id << 16));
    } else {
        unsigned char *proc = r_llc_proc_get(link_id, 1);

        if (r_llc_proc_state_get(proc) != 14) {
            uint32_t state = r_llc_proc_state_get(proc);
            r_ble_log_internal_x1(UINT32_C(0x800300a5),
                                  log_base | (state << 16));
        } else {
            ltk_reply_memcpy(proc + 16, (const unsigned char *)param + 2, 16);
            r_llc_rem_encrypt_proc_continue_eco(link_id, 14, 0);
            status = 0;
        }
    }

    r_llc_cmd_cmp_send(link_id, opcode, status);
    return 0;
}
