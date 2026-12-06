/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_model_get_user_data(void *model);
extern void *bt_mesh_ext_config_get(void);
extern void *bt_mesh_ext_funcs_get(void);
extern void notify_rpr_scan_stop_event(void *srv);
extern void reset_rpr_scan_state(void *srv);
extern void send_rpr_scan_status(void *model, void *ctx, uint8_t status);
extern int bt_mesh_lib_log_info(const char *fmt, ...);
extern int bt_mesh_lib_log_error(const char *fmt, ...);

void rpr_scan_stop(void *model, void *ctx, void *buf)
{
    (void)buf;
    uint8_t *srv = (uint8_t *)bt_mesh_ext_model_get_user_data(model);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    if (srv[16] != 0) {
        bt_mesh_lib_log_info("Stop Remote Provisioning Scan");
        notify_rpr_scan_stop_event(srv);
        reset_rpr_scan_state(srv);
    }

    if ((*(const uint32_t *)bt_mesh_ext_config_get()) & 2U) {
        typedef void (*fn280_t)(int, int, int);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(1, 2, 0);
        (*(fn280_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 280))(1, 3, 0);
    }

    send_rpr_scan_status(model, ctx, 0);
}
