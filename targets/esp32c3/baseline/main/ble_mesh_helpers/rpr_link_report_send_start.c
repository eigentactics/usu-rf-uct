/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_link_report_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    (void)cb_data;
    if (err != 0) {
        bt_mesh_lib_log_error("Start sending RP Link Report failed (err %d)", err);
    }
}
