/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *llc_env[];
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_ble_log_internal_x1(uint32_t log_code, uint32_t arg);
extern void *r_ke_msg_alloc(uint16_t msg_id, uint16_t dest_id,
                            uint16_t src_id, uint16_t payload_size);
extern void r_hci_send_2_host(void *payload);
extern void r_llc_le_ping_restart_hack(uint8_t link_id);

int f_llc_auth_payl_real_to_handler(uint16_t msg_id, const void *param,
                                   uint16_t dest_id, uint16_t src_id)
{
    (void)msg_id;
    (void)param;
    (void)src_id;

    uint32_t link_id = (uint32_t)dest_id >> 8;
    unsigned char *volatile *slot = &llc_env[link_id];

    /* The flag check uses the pointer saved before the config call. */
    const unsigned char *saved_env = *slot;
    const unsigned char *opts = r_sdk_config_get_opts();

    if (link_id >= opts[13]) {
        r_ble_log_internal_x1(UINT32_C(0x204f00b0), link_id);
        return 0;
    }

    const unsigned char *current_env = *slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u) {
        r_ble_log_internal_x1(UINT32_C(0x204f00b0), link_id);
        return 0;
    }

    if ((*(const uint16_t *)(saved_env + 66) & 0x20u) != 0u) {
        r_ble_log_internal_x1(UINT32_C(0x604f00b1), link_id);
        uint16_t *payload = r_ke_msg_alloc(0x1103u, (uint16_t)link_id,
                                           87u, 2u);
        *payload = (uint16_t)link_id;
        r_hci_send_2_host(payload);
        r_llc_le_ping_restart_hack((uint8_t)link_id);
    }

    return 0;
}
