/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *find_rpr_cli_pbr_link(void *cli, uint32_t addr);

void *bt_mesh_rpr_cli_find_link(void *cli, uint32_t addr)
{
    return find_rpr_cli_pbr_link(cli, addr);
}
