/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_route_table[80];

struct route_location {
    int8_t child;
    uint8_t reserved;
    int16_t entry;
};

_Static_assert(offsetof(struct route_location, entry) == 2,
               "Unexpected route location layout");

extern int32_t esp_mesh_get_child_idx(void *, void *, uint32_t, uint32_t);
extern uint32_t esp_mesh_lookup_route(void *, uint32_t, struct route_location *);
extern uint32_t mesh_update_route_table(int32_t, uint32_t, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*osi_u32_fn)(void);

static const char mesh_tag[] = "mesh";
static const char route_file[] = "mesh_route.c";

static const char null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char new_table_fmt[] =
    "E (%d) %s: [%s,%d] !!!MESH_ROUTE_TABLE_NEW route table[cidx:%d] fail, heap:%d\n";
static const char update_table_fmt[] =
    "I (%d) %s: %d<route>update route table fail, cidx[%d], err:0x%x, heap:%d\n";
static const char full_table_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static void store_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static uint8_t *route_entries(int32_t child)
{
    const uint8_t *p = mesh_route_table + 40 + (ptrdiff_t)child * 4;
    uint32_t address = (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
                       ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)address;
}

static int route_table_full(const uint8_t *count, const uint8_t *capacity)
{
    uint16_t used = load_le16(count);
    return used != 0 && used >= load_le16(capacity);
}

uint32_t esp_mesh_monitor_nonassociated_children(void *associated,
                                                void *nonassociated,
                                                uint32_t arg2,
                                                uint32_t arg3)
{
    if (associated == NULL || nonassociated == NULL) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((osi_u32_fn)osi[85])();
                log(3, mesh_tag, null_args_fmt, (int32_t)timestamp,
                    mesh_tag, route_file, associated == NULL ? 1051u : 1052u);
            }
        }
        return 0x4008u;
    }

    /* The child-index call receives the entry argument registers unchanged. */
    int32_t child = esp_mesh_get_child_idx(associated, nonassociated, arg2, arg3);
    if (child == -1)
        return UINT32_MAX;

    struct route_location location;
    esp_mesh_lookup_route(nonassociated, 0, &location);

    int32_t old_child = location.child;
    if (old_child == child)
        return 0;

    int32_t old_entry = location.entry;
    if (old_entry != -1) {
        uint8_t *entry = route_entries(old_child) + (ptrdiff_t)old_entry * 6;
        void *(*volatile clear_bytes)(void *, int, size_t) = memset;
        clear_bytes(entry, 0, 6);
        mesh_update_route_table(old_child, 2, 1);
    } else if (old_child != -1) {
        return 0;
    }

    if (route_entries(child) == NULL &&
        mesh_update_route_table(child, 0, 0) != 0) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((osi_u32_fn)osi[85])();
            uint32_t heap = ((osi_u32_fn)g_osi_funcs_p[46])();
            log(1, mesh_tag, new_table_fmt, (int32_t)timestamp,
                mesh_tag, route_file, 1092, child, (int32_t)heap);
        }
        return UINT32_MAX;
    }

    uint8_t *count = mesh_route_table + (ptrdiff_t)child * 2;
    const uint8_t *capacity = count + 20;

    if (route_table_full(count, capacity)) {
        uint32_t error = mesh_update_route_table(child, 2, 0);
        if (error != 0) {
            if (error != 0x4007u && g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    uint32_t timestamp = ((osi_u32_fn)osi[85])();
                    uint32_t heap = ((osi_u32_fn)g_osi_funcs_p[46])();
                    log(3, mesh_tag, update_table_fmt, (int32_t)timestamp,
                        mesh_tag, 1104, child, (unsigned)error, (int32_t)heap);
                }
            }
            return UINT32_MAX;
        }
    }

    if (route_table_full(count, capacity)) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((osi_u32_fn)osi[85])();
            log(1, mesh_tag, full_table_fmt, (int32_t)timestamp,
                mesh_tag, route_file, 1113);
        }
    }

    uint16_t next = load_le16(count);
    uint8_t *entries = route_entries(child);
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    copy_bytes(entries + (size_t)next * 6, nonassociated, 6);
    store_le16(count, (uint16_t)(load_le16(count) + 1u));
    return 0x4032u;
}
