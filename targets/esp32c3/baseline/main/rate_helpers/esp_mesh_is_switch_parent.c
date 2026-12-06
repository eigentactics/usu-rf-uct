/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_last_parent[116];
extern uint8_t g_mesh_last_parent_ie[58];
extern void *g_mesh_last_parent_chain;
extern void **g_osi_funcs_p;

extern uint32_t is_mesh_last_parent(void *, void *, void *, void *);
extern int esp_mesh_get_ap_connections(void);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

static const char ignore_router_fmt[] =
    "I (%d) %s: %d[monitor]ignore router:%s\n";

static const char new_parent_fmt[] =
    "I (%d) %s: %d[monitor]new parent:%02x:%02x:%02x:%02x:%02x:%02x"
    "<layer:%d, rssi:%d, assoc:%d>"
    "current parent:%02x:%02x:%02x:%02x:%02x:%02x"
    "<layer:%d, rssi:%d, assoc:%d>max cnx:%d\n";

static const char no_change_fmt[] =
    "I (%d) %s: %d[monitor]no change, parent:%02x:%02x:%02x:%02x:%02x:%02x"
    ", rssi:%d\n";

static inline unsigned load_le16(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static inline const unsigned char *parent_ie(const unsigned char *parent)
{
    const unsigned char *p = parent + 92;
    uint32_t address = (uint32_t)p[0]
                     | ((uint32_t)p[1] << 8)
                     | ((uint32_t)p[2] << 16)
                     | ((uint32_t)p[3] << 24);

    return (const unsigned char *)(uintptr_t)address;
}

static inline int parent_rssi(const unsigned char *parent)
{
    int byte = parent[44];
    return byte < 128 ? byte : byte - 256;
}

uint32_t esp_mesh_is_switch_parent(void *arg0, void *arg1,
                                   void *arg2, void *arg3)
{
    const unsigned char *parent = arg0;
    uint32_t log_level = g_log_level;
    int ignore_router = parent_ie(parent) == 0;
    uint32_t do_switch = 0;

    if (!ignore_router)
        do_switch = is_mesh_last_parent(arg0, arg1, arg2, arg3) == 0;

    if (log_level <= 2)
        return do_switch;

    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return do_switch;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    if (log == 0)
        return do_switch;

    int timestamp = (int)((mesh_timestamp_fn)osi[85])();

    if (ignore_router) {
        log(3, mesh_tag, ignore_router_fmt, timestamp, mesh_tag, 690,
            (const char *)(parent + 6));
    } else if (do_switch) {
        uint32_t topology = g_mesh_topology;
        unsigned new_mac[6];
        unsigned old_mac[6];

        for (unsigned i = 0; i < 6; ++i)
            new_mac[i] = parent[i];

        const unsigned char *ie = parent_ie(parent);
        int new_layer = topology ? (int)load_le16(parent + 102) : ie[15];
        int new_assoc = ie[17];

        for (unsigned i = 0; i < 6; ++i)
            old_mac[i] = g_mesh_last_parent[i];

        int new_rssi = parent_rssi(parent);
        int old_layer = topology
            ? (int)load_le16((const unsigned char *)&g_mesh_last_parent_chain + 2)
            : g_mesh_last_parent_ie[15];
        int old_rssi = parent_rssi(g_mesh_last_parent);
        int old_assoc = g_mesh_last_parent_ie[17];
        int max_connections = esp_mesh_get_ap_connections();

        log(3, mesh_tag, new_parent_fmt, timestamp, mesh_tag, 694,
            new_mac[0], new_mac[1], new_mac[2],
            new_mac[3], new_mac[4], new_mac[5],
            new_layer, new_rssi, new_assoc,
            old_mac[0], old_mac[1], old_mac[2],
            old_mac[3], old_mac[4], old_mac[5],
            old_layer, old_rssi, old_assoc, max_connections);
    } else {
        log(3, mesh_tag, no_change_fmt, timestamp, mesh_tag, 714,
            (unsigned)parent[0], (unsigned)parent[1], (unsigned)parent[2],
            (unsigned)parent[3], (unsigned)parent[4], (unsigned)parent[5],
            parent_rssi(parent));
    }

    return do_switch;
}
