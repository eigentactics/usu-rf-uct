/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_config_get(void);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_scan_report_sent(int err, void *cb_data)
{
    bt_mesh_lib_log_info("Remote Provisioning Scan Report sent (err %d)", err);
    uint8_t *srv = (uint8_t *)cb_data;
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    for (uint32_t i = 0; ; i++) {
        uint16_t max_items = *(const uint16_t *)((const uint8_t *)bt_mesh_ext_config_get() + 32);
        if (i >= max_items) {
            break;
        }
        uint8_t *dev = *(uint8_t **)(srv + 48) + i * 24;
        if (dev[0] & 1) {
            dev[0] = (uint8_t)((dev[0] & ~3U) | 2U);
            return;
        }
    }
}
