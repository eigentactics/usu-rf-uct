/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int w60_df_cli_send_msg_with_none(void *common);

int bt_mesh_path_discovery_timing_ctl_get(void *common)
{
    return w60_df_cli_send_msg_with_none(common);
}
