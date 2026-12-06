/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern void *mesh_conn_mutex;
extern uint8_t s_parent_idle_list[8];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_mesh_scan_req;
extern uint8_t s_mesh_scan_done;

extern void esp_mesh_ap_list_clear(void *);
extern void mesh_mutex_lock(void *, const char *, uint32_t);
extern void mesh_mutex_unlock(void *, const char *, uint32_t);

uint32_t esp_mesh_conn_init(void *conn, void *unused,
                            uint32_t unused2, uint32_t unused3)
{
    (void)unused;
    (void)unused2;
    (void)unused3;

    if (conn == NULL)
        return UINT32_MAX;

    unsigned char *bytes = conn;
    if (bytes[704] == 1)
        return 0;

    typedef void *(*mutex_create_fn)(void);
    mutex_create_fn create_mutex = (mutex_create_fn)g_osi_funcs_p[19];
    mesh_conn_mutex = create_mutex();
    if (mesh_conn_mutex == NULL)
        return UINT32_MAX;

    esp_mesh_ap_list_clear(s_parent_idle_list);
    esp_mesh_ap_list_clear(s_parent_map_list);

    void *mutex = mesh_conn_mutex;
    s_mesh_scan_req = 0;
    s_mesh_scan_done = 1;
    mesh_mutex_lock(mutex, __func__, 0x18b5u);

    memset(conn, 0, 712);
    mutex = mesh_conn_mutex;
    bytes[704] = 1;

    mesh_mutex_unlock(mutex, __func__, 0x18b8u);
    return 0;
}
