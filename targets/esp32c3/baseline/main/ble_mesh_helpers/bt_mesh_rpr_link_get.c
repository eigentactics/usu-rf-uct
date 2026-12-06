/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
struct bt_mesh_rpr_cli;
struct bt_mesh_rpr_node;
struct bt_mesh_rpr_link;

extern int w60_rpr_cli_send_msg_with_none(struct bt_mesh_rpr_cli *cli,
                              const struct bt_mesh_rpr_node *srv,
                              struct bt_mesh_rpr_link *status);

int bt_mesh_rpr_link_get(struct bt_mesh_rpr_cli *cli,
                        const struct bt_mesh_rpr_node *srv,
                        struct bt_mesh_rpr_link *status)
{
    return w60_rpr_cli_send_msg_with_none(cli, srv, status);
}
