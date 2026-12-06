/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern void *find_rpr_cli_pbr_link(void *cli, uint32_t addr);
extern void remove_rpr_cli_pbr_link(void *link);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

void bt_mesh_rpr_cli_handle_link_timeout(void *cli, uint32_t addr, uint32_t opcode)
{
    if (opcode == 0x8058) {
        return;
    }

    void *link = find_rpr_cli_pbr_link(cli, addr);
    if (link != NULL) {
        remove_rpr_cli_pbr_link(link);
    } else {
        bt_mesh_lib_log_debug("HdlTmONulLinkForDst:%04x", addr);
    }
}
