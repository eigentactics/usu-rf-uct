/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *find_rpr_cli_pbr_link(void *cli, uint32_t addr);
extern void remove_rpr_cli_pbr_link(void *link);
extern void bt_mesh_lib_log_info(const char *fmt, ...);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

int bt_mesh_rpr_cli_handle_link_rsp(void *cli, uint32_t addr, uint32_t status, uint32_t state, uint32_t close)
{
    void *link = find_rpr_cli_pbr_link(cli, addr);
    if (link == NULL && (close & 1U)) {
        if (state != 0) {
            bt_mesh_lib_log_debug("PB-Remote link not exists, dst 0x%04x", addr);
            return -22;
        }
        bt_mesh_lib_log_info("Handle Link %s, status 0x%02x, RPState 0x%02x", "Report", status, 0);
        return 0;
    }

    bt_mesh_lib_log_info("Handle Link %s, status 0x%02x, RPState 0x%02x", close ? "Report" : "Status", status, state);
    if (status != 0 || state == 0 || state == 4) {
        if (link != NULL) {
            remove_rpr_cli_pbr_link(link);
        }
    }
    return 0;
}
