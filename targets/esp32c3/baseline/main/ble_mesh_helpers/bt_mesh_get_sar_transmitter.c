/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct bt_mesh_sar_tx;
extern struct bt_mesh_sar_tx sar_tx;

struct bt_mesh_sar_tx *bt_mesh_get_sar_transmitter(void)
{
    return &sar_tx;
}
