/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *bt_mesh_ext_timer_get_with_work(void *work);
extern int bt_mesh_ext_timer_free(void *timer);
extern void *bt_mesh_ext_prov_link_get_with_work(void *work);
extern void remove_rpr_cli_pbr_link(void *link);
extern void bt_mesh_lib_log_warn(const char *fmt, ...);

void rpr_cli_link_open_timeout(void *work)
{
    void *timer = bt_mesh_ext_timer_get_with_work(work);
    if (timer == NULL) {
        bt_mesh_lib_log_warn("InvTmrWork:%p", work);
        return;
    }

    if (bt_mesh_ext_timer_free(timer) != 0) {
        bt_mesh_lib_log_warn("TmrArdyRels:%p", timer);
        return;
    }

    void *link = bt_mesh_ext_prov_link_get_with_work(work);
    if (link == NULL) {
        return;
    }

    bt_mesh_lib_log_warn("rpr client link timeout");
    remove_rpr_cli_pbr_link(link);
}
