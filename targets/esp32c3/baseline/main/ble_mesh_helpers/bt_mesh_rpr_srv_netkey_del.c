/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *rpr_srv;
extern void *bt_mesh_ext_funcs_get(void);
extern void notify_rpr_scan_stop_event(void *srv);
extern void reset_rpr_scan_state(void *srv);
extern int bt_mesh_lib_log_error(const char *fmt, ...);
extern int bt_mesh_lib_log_info(const char *fmt, ...);

int bt_mesh_rpr_srv_netkey_del(uint16_t net_idx)
{
    uint8_t *srv = rpr_srv;
    if (!srv) {
        bt_mesh_lib_log_error("No Remote Provisioning Server context provided");
        return 0;
    }

    if (srv[64] != 0 && *(uint16_t *)(srv + 90) == net_idx) {
        typedef void (*fn8_t)(int);
        typedef void *(*fn4_t)(void);
        typedef void (*fn588_t)(void *, int);

        (*(fn8_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 8))(2);
        fn588_t fn588 = *(fn588_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 588);
        void *link = (*(fn4_t *)((uint8_t *)bt_mesh_ext_funcs_get() + 4))();
        fn588(link, 2);
        rpr_srv[64] = 0;
        return 0;
    }

    if (srv[16] != 0 && *(uint16_t *)(srv + 30) == net_idx) {
        bt_mesh_lib_log_info("Stop Remote Provisioning Scan");
        notify_rpr_scan_stop_event(rpr_srv);
        reset_rpr_scan_state(rpr_srv);
    }

    return 0;
}
