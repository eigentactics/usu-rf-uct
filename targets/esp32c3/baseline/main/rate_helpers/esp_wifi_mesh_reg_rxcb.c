/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void **g_osi_funcs_p;
extern void *g_wifi_global_lock;
extern void *mesh_rxcb;

typedef void (*mesh_lock_op_t)(void *);

void esp_wifi_mesh_reg_rxcb(void *callback)
{
    mesh_lock_op_t lock = (mesh_lock_op_t)g_osi_funcs_p[21];
    lock(g_wifi_global_lock);

    mesh_rxcb = callback;

    mesh_lock_op_t unlock = (mesh_lock_op_t)g_osi_funcs_p[22];
    unlock(g_wifi_global_lock);
}
