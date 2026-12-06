/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void bt_mesh_rpr_cli_link_close(void *link, uint32_t reason);

void rpr_cli_link_close_cb(void *link, uint32_t reason)
{
    bt_mesh_rpr_cli_link_close(link, reason);
}
