/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llc_env_tag;

extern struct llc_env_tag *volatile llc_env[];
extern const void *r_sdk_config_get_opts(void);
extern void r_llc_loc_con_upd_proc_continue_hack(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t status);
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);

uint32_t r_llc_loc_con_upd_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                     const void *error_data)
{
    const volatile unsigned char *env =
        (const volatile unsigned char *)llc_env[link_id];
    uint32_t state = 3u - (*(const volatile uint16_t *)(env + 66) & 1u);
    const unsigned char *data = (const unsigned char *)error_data;
    uint32_t status = 0;

    switch (error_type) {
    case 0:
        status = data[0];
        state = 6;
        break;
    case 1:
        if (data[1] == 15)
            status = 26;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] == 15)
            status = data[2];
        break;
    default:
        break;
    }

    if (status != 0) {
        if (status == 25 || status == 26) {
            const unsigned char *opts =
                (const unsigned char *)r_sdk_config_get_opts();

            if (link_id < opts[13]) {
                volatile unsigned char *current =
                    (volatile unsigned char *)llc_env[link_id];

                if (current != 0)
                    current[48] = (unsigned char)(current[48] & 0xfdu);
            }
        }

        r_llc_loc_con_upd_proc_continue_hack(link_id, state, status);
    }

    return r_ble_log_internal_x1(UINT32_C(0x804f008b),
                                 link_id | (error_type << 8) |
                                 (status << 16) | (state << 24));
}
