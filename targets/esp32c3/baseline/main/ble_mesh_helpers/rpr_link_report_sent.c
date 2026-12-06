/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_link_report_sent(int err, void *cb_data)
{
    if (err != 0) {
        bt_mesh_lib_log_error("Failed to send RP Link Report (err %d)", err);
        return;
    }

    bt_mesh_lib_log_info("RP Link Report sent, state 0x%02x", *(const uint8_t *)((const uint8_t *)cb_data + 64));
}
