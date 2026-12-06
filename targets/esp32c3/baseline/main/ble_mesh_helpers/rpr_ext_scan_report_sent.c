/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void notify_rpr_ext_scan_stop_event(void *srv, void *ext_scan);
extern void reset_rpr_ext_scan(void *ext_scan);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_ext_scan_report_sent(int err, void *cb_data)
{
    bt_mesh_lib_log_info("Remote Provisioning Extended Scan Report sent (err %d)", err);
    uint8_t *ext_scan = (uint8_t *)cb_data;
    if (!ext_scan) {
        bt_mesh_lib_log_error("No extended scan context provided");
        return;
    }
    void *srv = *(void **)ext_scan;
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }
    if (ext_scan[4] & 1) {
        notify_rpr_ext_scan_stop_event(srv, ext_scan);
    }
    reset_rpr_ext_scan(ext_scan);
}
