/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_current_parent[92];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_is_root_fixed;
extern uint8_t s_is_parent_set;
extern uint16_t s_mesh_last_layer;
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_init_ps_type;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

/* The object code accesses the symbol itself as two halfwords. */
extern uint16_t mesh_chain_words[2] __asm__("g_mesh_chain");

extern void mesh_set_root_candidate_ie(const uint8_t *, int, int, int);
extern void esp_mesh_process_ps_type(unsigned, uint32_t);
extern void mesh_set_ie(void) __asm__("esp_mesh_set_ie.constprop.0.isra.0");
extern void esp_mesh_sta_connect(const char *, int);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

uint32_t mesh_nwk_manual_networking(void *arg)
{
    const uint8_t *request = arg;
    uint8_t *const root = (uint8_t *)&g_mesh_is_root;
    const unsigned type = request[0];

    s_is_parent_set = 1;
    g_mesh_ie[7] = (uint8_t)type;

    const unsigned requested_layer =
        (unsigned)request[4] | ((unsigned)request[5] << 8);
    const uint32_t topology = g_mesh_topology;
    s_mesh_last_layer = (uint16_t)requested_layer;

    const unsigned max_layer = g_mesh_max_layer;
    if (topology == 0) {
        const uint8_t layer = (uint8_t)requested_layer;
        g_mesh_ie[14] = (uint8_t)(max_layer - layer);
        g_mesh_ie[15] = layer;
    } else {
        mesh_chain_words[0] = (uint16_t)(max_layer - requested_layer);
        mesh_chain_words[1] = (uint16_t)requested_layer;
    }

    if (type == 1) {
        const uint8_t flags = g_mesh_ie[30];
        const int rssi = (int)(int8_t)g_mesh_ie[29];
        g_is_root_fixed = 1;
        *root = 1;
        g_mesh_ie[30] = (uint8_t)(flags & ~0x08u);
        mesh_set_root_candidate_ie(g_mesh_self_map_addr, rssi, 0, 0);
        g_mesh_ie[30] |= 0x40u;
    } else {
        g_is_root_fixed = 0;
        *root = 0;
        mesh_set_root_candidate_ie(0, 0, 0, 0);
    }

    const unsigned layer =
        g_mesh_topology == 0 ? g_mesh_ie[15] : mesh_chain_words[1];
    g_mesh_ie[24] = (uint8_t)(layer == 2);
    g_mesh_ie[25] = 0;
    const unsigned is_root = *root;
    g_mesh_ie[20] = (uint8_t)(layer == 1);
    g_mesh_ie[21] = 0;
    g_mesh_ie[22] = 1;
    g_mesh_ie[23] = 0;
    g_mesh_ie[7] = 0;
    if (is_root != 0 && (g_mesh_ext_cfg[196] & 2u) != 0)
        g_mesh_ie[7] = 1;

    esp_mesh_process_ps_type(g_mesh_ie[7], g_mesh_init_ps_type);

    if (g_is_root_fixed == 0) {
        const uint8_t vote_flags = g_mesh_ext_vote_state[0];
        g_mesh_ie[50] = 0;
        g_mesh_ext_vote_state[0] = (uint8_t)(vote_flags & ~0x03u);
        g_mesh_ie[30] &= (uint8_t)~0x02u;
    }
    g_mesh_ie[30] &= (uint8_t)~0x10u;
    mesh_set_ie();

    const unsigned root_after_update = *root;
    const uint32_t log_level = g_log_level;
    const int no_router =
        root_after_update != 0 && (g_mesh_ext_cfg[196] & 2u) != 0;

    if (log_level > 2) {
        void **const osi = g_osi_funcs_p;
        if (osi != 0) {
            const mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != 0) {
                static const char tag[] = "mesh";
                const int timestamp = (int)((mesh_timestamp_fn)osi[85])();

                if (no_router) {
                    log(3, tag,
                        "I (%d) %s: [MANUAL]designated as root and router is not set\n",
                        timestamp, tag);
                } else {
                    const char *const target = *root != 0 ? "router" : "parent";
                    const uint8_t *const parent = g_mesh_current_parent;
                    const int parent_layer = (int)(g_mesh_topology == 0
                        ? g_mesh_ie[15] : mesh_chain_words[1]) - 1;
                    const char *const action = request[6] != 0 ? "connect" : "";

                    log(3, tag,
                        "I (%d) %s: [MANUAL]connect to %s:%s, "
                        "%02x:%02x:%02x:%02x:%02x:%02x[layer:%d], "
                        "ID:%02x:%02x:%02x:%02x:%02x:%02x<%s>\n",
                        timestamp, tag, target, (const char *)(parent + 6),
                        (unsigned)parent[0], (unsigned)parent[1],
                        (unsigned)parent[2], (unsigned)parent[3],
                        (unsigned)parent[4], (unsigned)parent[5], parent_layer,
                        (unsigned)g_mesh_ie[8], (unsigned)g_mesh_ie[9],
                        (unsigned)g_mesh_ie[10], (unsigned)g_mesh_ie[11],
                        (unsigned)g_mesh_ie[12], (unsigned)g_mesh_ie[13], action);
                }
            }
        }
    }

    if (!no_router && request[6] != 0)
        esp_mesh_sta_connect("mesh_nwk_manual_networking", 0x1614);

    return 0;
}
