/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_sta_cnx_times;
extern uint16_t s_mesh_last_layer;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t mesh_select_is_better_parent(uint32_t, void *, void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_parent.c";

static unsigned mesh_load_le16(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static unsigned char *mesh_load_ptr(const unsigned char *p)
{
    uint32_t addr = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (unsigned char *)(uintptr_t)addr;
}

static int mesh_layer2_limit(unsigned root_cap, unsigned assoc_cap)
{
    /* RV32 DIV returns -1 for a zero divisor. */
    return assoc_cap ? ((int)root_cap - 1) / (int)assoc_cap : -1;
}

uint32_t mesh_select_parent_limit_layer2_cap(void *list_arg, void *required,
                                           uint32_t unused2, uint32_t unused3)
{
    const unsigned char *list = list_arg;
    unsigned char *node;
    unsigned char *best = 0;
    unsigned char *fallback = 0;

    (void)unused2;
    (void)unused3;

    if (!list)
        return 0;
    node = mesh_load_ptr(list);
    if (!node || !list[4] || !required)
        return 0;

    for (; node; node = mesh_load_ptr(node + 112)) {
        const unsigned char *ie;

        if (node[108])
            continue;
        ie = mesh_load_ptr(node + 92);
        if (!ie) {
            node[108] = 1;
            fallback = node;
            continue;
        }

        if (s_sta_cnx_times) {
            unsigned layer2_cap = mesh_load_le16(ie + 24);
            if (layer2_cap > 100) {
                unsigned root_cap = mesh_load_le16(ie + 20);
                if (root_cap) {
                    int overload = (int)layer2_cap
                                 - mesh_layer2_limit(root_cap, ie[16]);
                    void **osi = g_osi_funcs_p;
                    mesh_log_fn log = osi ? (mesh_log_fn)osi[83] : 0;

                    if (log) {
                        uint32_t now = ((mesh_timestamp_fn)osi[85])();
                        int cap = (int)mesh_load_le16(ie + 24);
                        int root = (int)mesh_load_le16(ie + 20);
                        int assoc = ie[16];
                        int limit = mesh_layer2_limit(root, assoc);
                        log(2, mesh_tag,
                            "W (%d) %s: [%s,%d] [layer:%d]overload:%d, "
                            "layer2_cap:%d%s%d, root_cap:%d, assoc_cap:%d\n\n",
                            (int)now, mesh_tag, mesh_file, 0x1c83,
                            (int)s_mesh_last_layer, overload, cap,
                            limit < cap ? ">" : "<=", limit, root, assoc);
                    }

                    if (overload >= (int)ie[16]) {
                        osi = g_osi_funcs_p;
                        log = osi ? (mesh_log_fn)osi[83] : 0;
                        if (log) {
                            uint32_t now = ((mesh_timestamp_fn)osi[85])();
                            log(2, mesh_tag,
                                "W (%d) %s: [%s,%d] [SKIP]overload:%d, "
                                "map_ie->assoc_cap:%d\n",
                                (int)now, mesh_tag, mesh_file, 0x1c8d,
                                overload, (int)ie[16]);
                        }
                        continue;
                    }
                }
            }
        }

        if (ie[7] != 1 && mesh_load_le16(ie + 22) > 100) {
            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                mesh_log_fn log = osi ? (mesh_log_fn)osi[83] : 0;
                if (log) {
                    uint32_t now = ((mesh_timestamp_fn)osi[85])();
                    log(3, mesh_tag,
                        "I (%d) %s: %d, map[%02x:%02x:%02x:%02x:%02x:%02x], "
                        "self capacity:%d>%d\n",
                        (int)now, mesh_tag, 0x1c93,
                        (unsigned)node[0], (unsigned)node[1],
                        (unsigned)node[2], (unsigned)node[3],
                        (unsigned)node[4], (unsigned)node[5],
                        (int)mesh_load_le16(ie + 22), 100);
                }
            }
            continue;
        }

        if (!best || mesh_select_is_better_parent(1, node, best))
            best = node;
    }

    if (best)
        return (uint32_t)(uintptr_t)best;
    if (fallback)
        return (uint32_t)(uintptr_t)fallback;

    {
        void **osi = g_osi_funcs_p;
        mesh_log_fn log = osi ? (mesh_log_fn)osi[83] : 0;
        if (log) {
            uint32_t now = ((mesh_timestamp_fn)osi[85])();
            log(2, mesh_tag, "W (%d) %s: [%s,%d] [PARENT]not found\n",
                (int)now, mesh_tag, mesh_file, 0x1cb9);
        }
    }
    return 0;
}
