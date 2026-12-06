/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *fsm_mutex;

extern void bt_mesh_ext_r_mutex_free(void *mutex);
extern void bt_mesh_ext_free(void *ptr);
extern void bt_mesh_lib_log_info(const char *fmt, ...);

int bt_mesh_directed_forwarding_deinit(void)
{
    bt_mesh_ext_r_mutex_free(fsm_mutex);
    bt_mesh_ext_free(fsm_mutex);
    bt_mesh_lib_log_info("Forwarding table deinit");
    return 0;
}
