/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_parent_idle_list[8];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_mesh_scan_req;
extern uint8_t s_mesh_scan_done;
extern void *mesh_conn_mutex;
extern void **g_osi_funcs_p;

extern void esp_mesh_ap_list_clear(void *list);
extern void mesh_mutex_lock(void *mutex, const char *func, unsigned line);
extern void mesh_mutex_unlock(void *mutex, const char *func, unsigned line);
extern void *mesh_conn_memset(void *dst, int value, size_t size)
    __asm__("memset");

uint32_t esp_mesh_conn_deinit(void *conn)
{
    static const char func[] = "esp_mesh_conn_deinit";
    void *mutex;

    if (conn == NULL)
        return UINT32_MAX;
    if (((const uint8_t *)conn)[704] == 0)
        return 0;

    esp_mesh_ap_list_clear(s_parent_idle_list);
    esp_mesh_ap_list_clear(s_parent_map_list);

    mutex = mesh_conn_mutex;
    s_mesh_scan_req = 0;
    s_mesh_scan_done = 1;
    mesh_mutex_lock(mutex, func, 0x18c9);

    mesh_conn_memset(conn, 0, 712);
    mesh_mutex_unlock(mesh_conn_mutex, func, 0x18cb);

    mutex = mesh_conn_mutex;
    if (mutex != NULL) {
        void (*delete_mutex)(void *) = (void (*)(void *))g_osi_funcs_p[14];
        delete_mutex(mutex);
        mesh_conn_mutex = NULL;
    }

    return 0;
}
