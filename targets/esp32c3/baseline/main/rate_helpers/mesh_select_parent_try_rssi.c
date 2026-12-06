/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint8_t s_parent_rssi_threshold[12];
extern uint8_t s_rssi_backoff_times;
extern uint16_t s_mesh_last_layer;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern uint32_t mesh_select_is_better_parent(uint32_t, void *, void *);

typedef uint16_t mesh_alias_u16 __attribute__((__may_alias__));
typedef uint32_t mesh_alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_log_tag[] = "mesh";
static const char mesh_selection_label[] = "selection";
static const char mesh_weak_label[] = "weak";
static const char mesh_try_format[] =
    "I (%d) %s: %d[%s]try rssi_threshold:%d, backoff times:%d, "
    "max:%d<%d,%d,%d>\n";
static const char mesh_not_found_format[] =
    "I (%d) %s: %d[parent]not found, rssi_threshold:%d, backoff:%d\n";

static uint32_t mesh_load_word(const void *p)
{
    return *(const mesh_alias_u32 *)p;
}

static uint8_t *mesh_load_pointer(const void *p)
{
    return (uint8_t *)(uintptr_t)mesh_load_word(p);
}

uint32_t mesh_select_parent_try_rssi(void *list, void *options,
                                    uint32_t unused, uint32_t threshold_out)
{
    uint8_t *node;
    uint8_t *best = 0;
    uint8_t *fallback = 0;
    const uint8_t *opts = options;
    int32_t threshold;

    (void)unused;

    if (!list)
        return 0;
    node = mesh_load_pointer(list);
    if (!node || !((const uint8_t *)list)[4] || !opts || !threshold_out)
        return 0;

    if (opts[5]) {
        threshold = (int32_t)mesh_load_word(g_mesh_cfg_switch_parent + 4);
        s_mesh_last_layer = 1;
    } else {
        uint32_t reduction = 5u * (s_rssi_backoff_times / 5u);
        threshold = (int32_t)(
            mesh_load_word(g_mesh_cfg_switch_parent + 8) - reduction);
        int32_t floor = (int32_t)mesh_load_word(s_parent_rssi_threshold + 8);
        if (threshold < floor)
            threshold = floor;
    }

    uint32_t log_level = g_log_level;
    *(mesh_alias_u32 *)(uintptr_t)threshold_out = (uint32_t)threshold;

    if (log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log_write = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
            const char *label = opts[5] ? mesh_weak_label : mesh_selection_label;
            int32_t floor = (int32_t)mesh_load_word(s_parent_rssi_threshold + 8);
            int32_t middle = (int32_t)mesh_load_word(s_parent_rssi_threshold + 4);
            int32_t strong = (int32_t)mesh_load_word(s_parent_rssi_threshold);
            log_write(3, mesh_log_tag, mesh_try_format, (int32_t)timestamp,
                      mesh_log_tag, 7388, label, threshold,
                      (int)s_rssi_backoff_times, 5, strong, middle, floor);
        }
    }

    uint32_t topology = g_mesh_topology;
    int32_t strong = (int32_t)mesh_load_word(s_parent_rssi_threshold);
    int32_t floor = (int32_t)mesh_load_word(s_parent_rssi_threshold + 8);

    do {
        if (node[108])
            continue;

        const uint8_t *ie = mesh_load_pointer(node + 92);
        if (!ie) {
            node[108] = 1;
            fallback = node;
            continue;
        }

        unsigned layer = topology
            ? *(const mesh_alias_u16 *)(node + 102)
            : ie[15];

        if (best) {
            unsigned best_layer = mesh_load_pointer(best + 92)[17];
            if ((best_layer == 0 || best_layer != layer) &&
                (int8_t)best[44] >= strong)
                return (uint32_t)(uintptr_t)best;
        }

        int32_t rssi = (int8_t)node[44];
        if (rssi < floor) {
            node[108] = 1;
        } else if (rssi >= threshold &&
                   (!best || mesh_select_is_better_parent(1, node, best))) {
            best = node;
        }
    } while ((node = mesh_load_pointer(node + 112)) != 0);

    if (best)
        return (uint32_t)(uintptr_t)best;
    if (fallback)
        return (uint32_t)(uintptr_t)fallback;

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log_write = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
            log_write(3, mesh_log_tag, mesh_not_found_format,
                      (int32_t)timestamp, mesh_log_tag, 7468, threshold,
                      (int)s_rssi_backoff_times);
        }
    }

    return 0;
}
