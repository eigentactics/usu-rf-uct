/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct bt_mesh_ext_config;

extern struct bt_mesh_ext_config mesh_ext_config;

struct bt_mesh_ext_config *bt_mesh_ext_config_get(void)
{
    return &mesh_ext_config;
}
