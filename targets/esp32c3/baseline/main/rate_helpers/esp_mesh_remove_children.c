/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern void *mesh_conn_mutex;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void esp_mesh_pack_rmv_announcement(int32_t, uint32_t);
extern void mesh_mutex_lock(void *, const char *, unsigned);
extern void mesh_mutex_unlock(void *, const char *, unsigned);
extern uint32_t esp_mesh_remove_child(uint8_t, uint32_t);
extern void esp_mesh_map_deauth(uint8_t *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t esp_mesh_remove_children(uint32_t reason, uint32_t announce)
{
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: %d[L:%d]deauth aid:%d, "
        "mac:%02x:%02x:%02x:%02x:%02x:%02x, reason:%d\n";
    _Alignas(uint32_t) uint8_t mac[6] = {0};

    if (announce != 0)
        esp_mesh_pack_rmv_announcement(-1, announce);

    for (unsigned slot = 0; slot < 10; ++slot) {
        const uint8_t *entry = g_mesh_conn + 64u * slot;

        mesh_mutex_lock(mesh_conn_mutex, __func__, 405);
        for (unsigned i = 0; i < sizeof mac; ++i)
            mac[i] = entry[i];
        uint32_t status = esp_mesh_remove_child((uint8_t)slot, 0);
        mesh_mutex_unlock(mesh_conn_mutex, __func__, 408);

        if (status != 0)
            continue;

        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != 0) {
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    int layer;

                    if (g_mesh_topology == 0) {
                        layer = g_mesh_ie[15];
                    } else {
                        const unsigned char *chain_storage =
                            (const unsigned char *)&g_mesh_chain;
                        layer = chain_storage[2] |
                                ((int)chain_storage[3] << 8);
                    }

                    log(3, tag, format, (int32_t)timestamp, tag, 410,
                        layer, (int)(slot + 1),
                        (unsigned)mac[0], (unsigned)mac[1],
                        (unsigned)mac[2], (unsigned)mac[3],
                        (unsigned)mac[4], (unsigned)mac[5],
                        (int32_t)reason);
                }
            }
        }

        esp_mesh_map_deauth(mac, reason);
    }

    return 0;
}
