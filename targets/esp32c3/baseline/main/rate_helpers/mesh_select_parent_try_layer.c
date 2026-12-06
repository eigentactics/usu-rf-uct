/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t s_layer_backoff_times;
extern void **g_osi_funcs_p;

extern uint32_t mesh_select_is_better_parent(uint32_t, void *, void *);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char log_tag[] = "mesh";

static const char try_layer_format[] =
    "I (%d) %s: %d[%s]try layer:%d, backoff times:%d, max:%d, "
    "rssi_threshold:%d\n";

static const char no_parent_format[] =
    "W (%d) %s: [%s,%d] [parent]not found, try_layer:%d, backoff:%d\n";

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint8_t *load_rv32_pointer(const uint8_t *p)
{
    uint32_t address = (uint32_t)p[0] |
                       ((uint32_t)p[1] << 8) |
                       ((uint32_t)p[2] << 16) |
                       ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)address;
}

uint32_t mesh_select_parent_try_layer(void *list, void *params,
                                      uint32_t unused, uint32_t rssi_threshold)
{
    const uint8_t *header = list;
    const uint8_t *options = params;
    uint8_t *node;
    uint8_t *best = NULL;
    uint8_t *fallback = NULL;
    uint32_t try_layer;
    uint32_t topology;

    (void)unused;

    if (header == NULL)
        return 0;
    node = load_rv32_pointer(header);
    if (node == NULL || header[4] == 0 || options == NULL)
        return 0;
    try_layer = load_le16(options);
    if (try_layer == 0)
        return 0;

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
            uint32_t now = timestamp();
            const char *mode = options[5] != 0 ? "weak" : "selection";

            log(3, log_tag, try_layer_format, (int32_t)now, log_tag,
                0x1d48, mode, (int)try_layer, (int)s_layer_backoff_times,
                2, (int32_t)rssi_threshold);
        }
    }

    topology = g_mesh_topology;
    for (; node != NULL; node = load_rv32_pointer(node + 112)) {
        uint8_t *info;
        uint32_t layer;

        if (node[108] != 0)
            continue;

        info = load_rv32_pointer(node + 92);
        if (info == NULL) {
            node[108] = 1;
            fallback = node;
            continue;
        }

        layer = topology == 0 ? info[15] : load_le16(node + 102);
        if (layer <= try_layer &&
            (best == NULL || mesh_select_is_better_parent(1, node, best) != 0))
            best = node;
    }

    if (best != NULL)
        return (uint32_t)(uintptr_t)best;
    if (fallback != NULL)
        return (uint32_t)(uintptr_t)fallback;

    {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
            uint32_t now = timestamp();

            log(2, log_tag, no_parent_format, (int32_t)now, log_tag,
                "mesh_parent.c", 0x1d83, (int)try_layer,
                (int)s_layer_backoff_times);
        }
    }

    return 0;
}
