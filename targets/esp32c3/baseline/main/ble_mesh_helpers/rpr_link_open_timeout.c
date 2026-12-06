/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_timer_get_user_data(void *work);
extern void bt_mesh_rpr_srv_send_link_report(void *model, uint8_t status);
extern void notify_rpr_srv_link_open_event(void *srv, uint8_t status);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_warn(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

void rpr_link_open_timeout(void *work)
{
    uint8_t *srv = (uint8_t *)bt_mesh_ext_timer_get_user_data(work);
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return;
    }

    bt_mesh_lib_log_warn("Remote open Link timeout");
    srv[64] = 0;
    bt_mesh_rpr_srv_send_link_report(*(void **)srv, 5);
    notify_rpr_srv_link_open_event(srv, 5);
    bt_mesh_lib_log_info("RstRprSrvState:%d:Cli:%04x:Uid:%s:Npi:%d", srv[64], *(uint16_t *)(srv + 92), srv + 65, srv[94]);

    srv[64] = 0;
    memset(srv + 65, 0, 16);
    volatile uint8_t *p = srv;
    for (int i = 81; i <= 93; i++) {
        p[i] = 0;
    }
    srv[94] = 3;
    srv[95] = 0;
    *(uint32_t *)(srv + 104) = 0;
}
