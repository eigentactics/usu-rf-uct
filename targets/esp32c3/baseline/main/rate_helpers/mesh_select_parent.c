/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint16_t s_mesh_last_layer;
extern uint8_t s_rssi_backoff_times;
extern uint8_t s_layer_backoff_times;
extern uint8_t g_mesh_last_parent[116];
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_select_set_ignore(void *, uint32_t, uint32_t *);
extern void *mesh_select_parent_try_rssi(void *, void *, uint32_t, int32_t *);
extern void mesh_update_current_parent(void *);
extern uint32_t is_mesh_last_parent(void *);
extern uint32_t mesh_select_is_better_parent(uint32_t, void *, void *);

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static uint16_t load_u16(const void *p, unsigned offset)
{
    uint16_t value;
    memcpy(&value, (const uint8_t *)p + offset, sizeof value);
    return value;
}

static uint8_t *load_ptr(const void *p, unsigned offset)
{
    uint32_t value;
    memcpy(&value, (const uint8_t *)p + offset, sizeof value);
    return (uint8_t *)(uintptr_t)value;
}

uint32_t mesh_select_parent(void *list, void *other_list, uint32_t settings_addr,
                            uint32_t unused)
{
    (void)unused;

    const uint8_t *list_bytes = list;
    if (!list_bytes || !load_ptr(list_bytes, 0))
        return 0;

    unsigned initial_count = list_bytes[4];
    if (!initial_count || !settings_addr)
        return 0;

    uint8_t *settings = (uint8_t *)(uintptr_t)settings_addr;
    unsigned try_layer = load_u16(settings, 0);
    unsigned ignore_mode = settings[2];
    unsigned restrict_router = settings[3];
    unsigned check_last_parent = settings[5];
    if (try_layer)
        --try_layer;

    int32_t rssi_threshold = 0;
    unsigned other_count = other_list ? ((const uint8_t *)other_list)[4] : 0;
    uint32_t ignored_count = 0;
    uint8_t *parent = mesh_select_set_ignore(list, ignore_mode, &ignored_count);
    unsigned count = list_bytes[4];

    if (count == ignored_count)
        return 0;
    if (parent) {
        s_mesh_last_layer = 1;
        return (uint32_t)(uintptr_t)parent;
    }

    uint8_t *head = load_ptr(list_bytes, 0);
    uint8_t *router = 0;
    uint32_t flagged_count = 0;

    if (!restrict_router && !ignore_mode) {
        for (uint8_t *entry = head; entry; entry = load_ptr(entry, 112)) {
            const uint8_t *ie = load_ptr(entry, 92);
            if (!ie)
                router = entry;
            else if (ie[30] & 0x40u)
                ++flagged_count;
        }
    }

    if (count == flagged_count + 1u && router) {
        s_mesh_last_layer = 1;
        return (uint32_t)(uintptr_t)router;
    }
    if (!ignore_mode && count == 1 && !load_ptr(head, 92)) {
        s_mesh_last_layer = 1;
        return (uint32_t)(uintptr_t)head;
    }

    parent = mesh_select_parent_try_rssi(list, settings,
                                         initial_count + other_count,
                                         &rssi_threshold);
    if (parent) {
        const uint8_t *ie = load_ptr(parent, 92);
        s_rssi_backoff_times = 0;
        uint16_t layer = 0;
        if (ie)
            layer = g_mesh_topology ? load_u16(parent, 102) : ie[15];

        if (!check_last_parent) {
            mesh_update_current_parent(parent);
        } else if (ie && !is_mesh_last_parent(parent) &&
                   !mesh_select_is_better_parent(0, parent, g_mesh_last_parent)) {
            s_layer_backoff_times = 0;
            goto not_found;
        }

        s_mesh_last_layer = load_ptr(parent, 92) ? (uint16_t)(layer + 1u) : 1;
        s_rssi_backoff_times = 0;
        s_layer_backoff_times = 0;
        return (uint32_t)(uintptr_t)parent;
    }

    ++s_rssi_backoff_times;

not_found:
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi) {
            mesh_log_fn log_fn = (mesh_log_fn)osi[83];
            if (log_fn) {
                static const char tag[] = "mesh";
                static const char format[] =
                    "I (%d) %s: %d[parent]not found, rssi_threshold:%d, "
                    "backoff[%d/max:%d], try_layer:%d, backoff[%d/max:%d]\n";
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                int layer_backoff = s_layer_backoff_times;
                int rssi_backoff = s_rssi_backoff_times;
                log_fn(3, tag, format, (int)timestamp, tag, 7723,
                       (int)rssi_threshold, rssi_backoff, 5, (int)try_layer,
                       layer_backoff, 2);
            }
        }
    }
    return 0;
}
