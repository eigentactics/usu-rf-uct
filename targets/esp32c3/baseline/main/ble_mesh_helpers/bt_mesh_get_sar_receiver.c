/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct bt_mesh_sar_rx;

extern struct bt_mesh_sar_rx sar_rx;

struct bt_mesh_sar_rx *bt_mesh_get_sar_receiver(void)
{
    return &sar_rx;
}
