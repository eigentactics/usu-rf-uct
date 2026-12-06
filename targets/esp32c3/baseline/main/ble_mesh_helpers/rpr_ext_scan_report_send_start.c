/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void notify_rpr_ext_scan_stop_event(void *srv, void *ext_scan);
extern void reset_rpr_ext_scan(void *ext_scan);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_ext_scan_report_send_start(uint16_t duration, int err, void *cb_data)
{
    (void)duration;
    if (!cb_data) {
        bt_mesh_lib_log_error("No extended scan context provided");
        return;
    }
    void *srv = *(void **)cb_data;
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }
    if (err) {
        notify_rpr_ext_scan_stop_event(srv, cb_data);
        reset_rpr_ext_scan(cb_data);
    }
}
