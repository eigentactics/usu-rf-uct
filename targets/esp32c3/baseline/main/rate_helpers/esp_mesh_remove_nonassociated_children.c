/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_mesh_rt_capacity;
extern uint8_t mesh_route_table[80];
extern void **g_osi_funcs_p;

struct route_location {
    int8_t child;
    uint8_t reserved;
    int16_t slot;
};

extern uint32_t esp_mesh_lookup_route(const uint8_t *, uint32_t,
                                      struct route_location *);
extern uint32_t mesh_update_route_table(uint32_t, uint32_t, uint32_t);

typedef uint16_t route_u16 __attribute__((__may_alias__));
typedef uint32_t route_u32 __attribute__((__may_alias__));

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char log_strings[] =
    "mesh_route.c\0\0\0\0"
    "mesh\0\0\0\0"
    "I (%d) %s: %s %u null args\n";

static const char invalid_child_format[] =
    "W (%d) %s: [%s,%d] [ANNOUNCE]receive announcement, "
    "invalid cidx:%d, sub_child_cnt:%d\n";

static const char invalid_count_format[] =
    "W (%d) %s: [%s,%d] [ANNOUNCE]receive announcement, "
    "invalid sub_child_cnt:%d, cidx:%d\n";

static void log_rejection(unsigned line, const char *format,
                          int32_t first, int32_t second)
{
    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    if (log == NULL)
        return;

    int32_t timestamp = (int32_t)((mesh_timestamp_fn)osi[85])();
    const char *tag = log_strings + 16;

    if (line == 1129)
        log(3, tag, format, timestamp, tag, log_strings, line);
    else
        log(2, tag, format, timestamp, tag, log_strings, (int)line,
            first, second);
}

uint32_t esp_mesh_remove_nonassociated_children(uint32_t, uint32_t);

/*
 * The retail entry reads a2 as the signed count whenever a1 is nonzero.
 * Bind the three-register implementation to the public symbol so that
 * callers supplying that register get the retail ABI behavior.
 */
uint32_t remove_nonassociated_children_rv32(uint32_t child, uint32_t list,
                                           int32_t count)
    __asm__("esp_mesh_remove_nonassociated_children");

uint32_t remove_nonassociated_children_rv32(uint32_t child, uint32_t list,
                                           int32_t count)
{
    if (list == 0) {
        if (g_log_level > 2)
            log_rejection(1129, log_strings + 24, 0, 0);
        return UINT32_C(0x4008);
    }

    int32_t cidx = (int32_t)child;
    if (cidx < 0 || cidx >= g_mesh_ext_cfg[189]) {
        log_rejection(1137, invalid_child_format, cidx, count);
        return UINT32_MAX;
    }

    if (count == 0 || (int32_t)g_mesh_rt_capacity < count) {
        log_rejection(1142, invalid_count_format, count, cidx);
        return UINT32_MAX;
    }

    const route_u16 *child_size =
        (const route_u16 *)(const void *)(mesh_route_table + 2u * child);
    if (*child_size == 0)
        return 0;

    const route_u32 *child_routes =
        (const route_u32 *)(const void *)(mesh_route_table + 40u + 4u * child);
    struct route_location location;
    location.child = -1;
    location.slot = -1;

    int removed = 0;
    int32_t i = 0;
    do {
        uint32_t address = list + 6u * (uint32_t)i;
        esp_mesh_lookup_route((const uint8_t *)(uintptr_t)address, 0,
                              &location);

        if (*child_size != 0 && location.child == cidx && location.slot != -1) {
            uint32_t entry = *child_routes
                           + (uint32_t)(6 * (int32_t)location.slot);
            memset((void *)(uintptr_t)entry, 0, 6);
            removed = 1;
        }
    } while (++i < count);

    if (!removed)
        return 0;

    mesh_update_route_table(child, 2, 1);
    return UINT32_C(0x4032);
}
