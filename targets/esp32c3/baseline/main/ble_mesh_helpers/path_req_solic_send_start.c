/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_lib_log_error(const char *fmt, ...);

void path_req_solic_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    (void)cb_data;
    if (err) {
        bt_mesh_lib_log_error("Send start, failed to send Path Request Solicitation");
    }
}
