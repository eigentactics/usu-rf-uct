/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*con_upd_error_handler_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_rem_con_upd_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                     void *error_data)
{
    const unsigned char *data = error_data;
    uint32_t status;
    uint32_t reason;

    switch (error_type) {
    case 0:
        status = data[0];
        reason = 11;
        break;
    case 2:
        status = data[1];
        reason = 9;
        break;
    case 3:
        if (data[1] != 16)
            return link_id;
        status = data[2];
        reason = 9;
        break;
    default:
        return link_id;
    }

    if (status == 0)
        return link_id;

    return ((con_upd_error_handler_t)r_ip_funcs_p[1536 / sizeof(void *)])(
        link_id, reason, status);
}
