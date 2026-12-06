/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);

void dep_node_update_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    (void)cb_data;
    if (err != 0) {
        bt_mesh_lib_log_error("Send start, failed to send Dependent Node Update");
    }
}
