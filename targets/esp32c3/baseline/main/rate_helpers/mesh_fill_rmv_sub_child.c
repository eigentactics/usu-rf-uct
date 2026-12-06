/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_route_table[80];
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char direct_child_fmt[] =
    "I (%d) %s: [TX-RMV]child:%02x:%02x:%02x:%02x:%02x:%02x, "
    "children_cnt:%d, rmv_children_cnt:%d\n";
static const char direct_sub_child_fmt[] =
    "I (%d) %s: [TX-RMV]sub-child:%02x:%02x:%02x:%02x:%02x:%02x, "
    "occupied:%d, rmv_children_cnt:%d\n";
static const char indexed_child_fmt[] =
    "I (%d) %s: [TX-RMV]child[%d]%02x:%02x:%02x:%02x:%02x:%02x, "
    "occupied:%d, rmv_children_cnt:%d[%d]allow_count:%d\n";
static const char indexed_sub_child_fmt[] =
    "I (%d) %s: [TX-RMV]sub-child:%02x:%02x:%02x:%02x:%02x:%02x, "
    "occupied:%d[%d]allow_count:%d\n";

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static const uint8_t *load_route_ptr(const uint8_t *p)
{
    uint32_t addr = (uint32_t)p[0] |
                    ((uint32_t)p[1] << 8) |
                    ((uint32_t)p[2] << 16) |
                    ((uint32_t)p[3] << 24);
    return (const uint8_t *)(uintptr_t)addr;
}

static mesh_log_fn get_logger(void ***osi)
{
    if (g_log_level <= 2)
        return NULL;
    *osi = g_osi_funcs_p;
    return *osi ? (mesh_log_fn)(*osi)[332 / 4] : NULL;
}

static int log_timestamp(void **osi)
{
    return (int)((mesh_timestamp_fn)osi[340 / 4])();
}

uint32_t mesh_fill_rmv_sub_child(void *child_index, void *output,
                                 uint32_t requested, uint32_t children)
{
    uint32_t index = (uint32_t)(uintptr_t)child_index;
    uint8_t *out = output;
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    void **osi;
    mesh_log_fn log;

    if ((int32_t)index >= 0 && index < g_mesh_ext_cfg[189]) {
        const uint8_t *child = g_mesh_conn + 64u * index;
        const uint8_t *count_slot = mesh_route_table + 2u * index;
        const uint8_t *ptr_slot = mesh_route_table + 40u + 4u * index;

        log = get_logger(&osi);
        if (log) {
            int stamp = log_timestamp(osi);
            log(3, mesh_tag, direct_child_fmt, stamp, mesh_tag,
                MAC_ARGS(child), (int32_t)children, (int32_t)requested);
        }
        copy_bytes(out, child, 6);

        if (load_le16(count_slot) != 0 && load_route_ptr(ptr_slot) != NULL) {
            log = get_logger(&osi);
            if (log) {
                int stamp = log_timestamp(osi);
                const uint8_t *sub_child = load_route_ptr(ptr_slot);
                log(3, mesh_tag, direct_sub_child_fmt, stamp, mesh_tag,
                    MAC_ARGS(sub_child), (int)load_le16(count_slot),
                    (int32_t)requested);
            }

            uint32_t allowed = requested - 1u;
            unsigned occupied = load_le16(count_slot);
            if ((int32_t)allowed > (int32_t)occupied)
                allowed = occupied;
            copy_bytes(out + 6, load_route_ptr(ptr_slot), 6u * allowed);
        }
        return 0;
    }

    uint32_t filled = 0;
    uint32_t offset = 0;
    uint32_t allowed = 0;

    for (index = 0; index < 10; ++index) {
        const uint8_t *child = g_mesh_conn + 64u * index;
        const uint8_t *count_slot = mesh_route_table + 2u * index;
        const uint8_t *ptr_slot = mesh_route_table + 40u + 4u * index;

        if (!(load_le16(child + 6) & 1u))
            continue;

        log = get_logger(&osi);
        if (log) {
            int stamp = log_timestamp(osi);
            log(3, mesh_tag, indexed_child_fmt, stamp, mesh_tag,
                (int)index, MAC_ARGS(child), (int)load_le16(count_slot),
                (int32_t)requested, (int32_t)filled, (int32_t)allowed);
        }

        copy_bytes((void *)((uintptr_t)out + offset), child, 6);
        unsigned limit = g_mesh_topology ? 162u : 139u;
        ++filled;
        if ((int32_t)filled > (int32_t)limit)
            return 0;

        unsigned occupied = load_le16(count_slot);
        offset += 6;
        if (occupied == 0 || load_route_ptr(ptr_slot) == NULL)
            continue;

        allowed = requested - filled;
        if ((int32_t)allowed > (int32_t)occupied)
            allowed = occupied;

        log = get_logger(&osi);
        if (log) {
            int stamp = log_timestamp(osi);
            const uint8_t *sub_child = load_route_ptr(ptr_slot);
            log(3, mesh_tag, indexed_sub_child_fmt, stamp, mesh_tag,
                MAC_ARGS(sub_child), (int)load_le16(count_slot),
                (int32_t)filled, (int32_t)allowed);
        }

        uint32_t bytes = 6u * allowed;
        filled += allowed;
        copy_bytes((void *)((uintptr_t)out + offset),
                   load_route_ptr(ptr_slot), bytes);
        offset += bytes;
    }
    return 0;
}
