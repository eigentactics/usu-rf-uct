/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern const unsigned char *prb_srv;
extern void bt_mesh_lib_log_error(const char *format, ...);

unsigned char bt_mesh_update_interval_state_get(void)
{
    const unsigned char *srv = prb_srv;

    if (srv != 0)
        return srv[5];

    bt_mesh_lib_log_error("Private Beacon Server model is not supported.");
    return 0;
}
