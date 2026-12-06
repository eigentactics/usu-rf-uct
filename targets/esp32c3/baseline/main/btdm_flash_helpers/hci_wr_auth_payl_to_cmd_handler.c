/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest_id,
                            uint16_t src_id, uint16_t param_len);
extern const uint8_t *r_sdk_config_get_opts(void);
extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern uint8_t r_llc_le_ping_set(uint32_t link_id, uint16_t timeout);
extern void r_hci_send_2_host(void *param);
extern const uint8_t *llc_env[];

static uint16_t load_u16(const void *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

int hci_wr_auth_payl_to_cmd_handler(uint32_t link_id, const void *param)
{
    const uint8_t *cmd = param;
    uint8_t *reply = r_ke_msg_alloc(0x1101, load_u16(cmd), 0x0c7c, 4);
    uint8_t status = 0x0c;

    if (link_id < r_sdk_config_get_opts()[13]) {
        const uint8_t *env = llc_env[link_id];

        if (env != NULL && (env[68] & 3u) != 3u &&
            r_sdk_config_get_opts_ext()[32] != 0) {
            status = r_llc_le_ping_set(link_id, load_u16(cmd + 2));
        }
    }

    reply[0] = status;
    uint16_t handle = load_u16(cmd);
    memcpy(reply + 2, &handle, sizeof handle);
    r_hci_send_2_host(reply);
    return 0;
}
