/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_llc_rem_con_upd_proc_continue_hack(uint32_t link_id,
                                                uint32_t state,
                                                uint32_t status);
extern uint32_t r_ble_log_internal_x1(uint32_t event, uint32_t value);

uint32_t r_llc_rem_con_upd_proc_err_cb(uint32_t link_id, uint32_t error_type,
                                     const uint8_t *data)
{
    uint32_t state = 9;
    uint32_t status = 0;

    switch (error_type) {
    case 0:
        status = data[0];
        state = 11;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] == 16)
            status = data[2];
        break;
    default:
        break;
    }

    if (status != 0)
        r_llc_rem_con_upd_proc_continue_hack(link_id, state, status);

    return r_ble_log_internal_x1(UINT32_C(0x804f008c),
                                 link_id | (error_type << 8) |
                                 (status << 16) | (state << 24));
}
