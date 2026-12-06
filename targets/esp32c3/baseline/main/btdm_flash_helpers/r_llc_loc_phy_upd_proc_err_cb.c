/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *llc_env[];
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_llc_loc_phy_upd_proc_continue_hack(uint32_t link_id,
                                               uint32_t state,
                                               uint32_t status);
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);

uint32_t r_llc_loc_phy_upd_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                    const unsigned char *data)
{
    uint32_t status = 0;

    switch (error_type) {
    case 0:
        status = data[0];
        break;
    case 1:
        if (data[1] == 22)
            status = 25;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] == 22)
            status = data[2];
        break;
    default:
        break;
    }

    if (status != 0) {
        if (status == 25 || status == 26) {
            const unsigned char *opts = r_sdk_config_get_opts();

            if (link_id < opts[13]) {
                unsigned char *env = llc_env[link_id];

                if (env != 0)
                    env[49] = (unsigned char)(env[49] & 0xfeu);
            }
        }

        r_llc_loc_phy_upd_proc_continue_hack(link_id, 0, status);
    }

    return r_ble_log_internal_x1(UINT32_C(0x804f00be),
                                (error_type << 8) | link_id | (status << 16));
}
