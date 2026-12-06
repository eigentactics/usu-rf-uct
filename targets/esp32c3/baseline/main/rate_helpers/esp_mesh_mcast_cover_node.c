/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ext_cfg[208];
extern void *mesh_conn_mutex;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_match_self(const void *);
extern void esp_mesh_lookup_route(const void *, int8_t *, void *);
extern void mesh_mutex_lock(void *, const char *, int);
extern void mesh_mutex_unlock(void *, const char *, int);

/* Keep these as external calls even when the copy or compare size is fixed. */
extern void *mesh_cover_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_cover_compare(const void *, const void *, size_t)
    __asm__("memcmp");

static const char cover_function[] = "esp_mesh_mcast_cover_node";
static const char cover_log_strings[] =
    "mesh_main.c\0mesh\0\0\0\0I (%d) %s: %s %u null args\n";
static const char cover_not_started[] = "I (%d) %s: mesh is not started\n";

typedef void (*cover_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*cover_timestamp_fn)(void);

static void cover_log(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    cover_log_fn log = (cover_log_fn)osi[83];
    if (log == NULL)
        return;

    int timestamp = (int)((cover_timestamp_fn)osi[85])();
    const char *tag = cover_log_strings + 12;

    if (line == 0) {
        log(3, tag, cover_not_started, timestamp, tag);
    } else {
        log(3, tag, cover_log_strings + 20, timestamp, tag,
            cover_log_strings, line);
    }
}

static uint32_t cover_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

struct cover_route_result {
    int8_t index;
    uint8_t reserved;
    int16_t slot;
};

struct cover_route_scratch {
    uint8_t padding[3];
    int8_t index;
    struct cover_route_result result;
};

static void cover_lookup(const uint8_t *addr, struct cover_route_scratch *out,
                         int lock_line, int unlock_line)
{
    mesh_mutex_lock(mesh_conn_mutex, cover_function, lock_line);
    esp_mesh_lookup_route(addr, &out->index, &out->result);
    mesh_mutex_unlock(mesh_conn_mutex, cover_function, unlock_line);
}

static int cover_index_valid(int index)
{
    return index >= 0 && index < g_mesh_ext_cfg[189];
}

uint32_t esp_mesh_mcast_cover_node(void *packet_ref, void *mode,
                                  uint32_t match_addr, uint32_t result_addr)
{
    if (!g_is_mesh_started) {
        cover_log(0);
        return 0x4004u;
    }
    if (packet_ref == NULL) {
        cover_log(302);
        return 0x4008u;
    }

    const uint8_t *packet =
        (const uint8_t *)(uintptr_t)cover_load_le32(packet_ref);
    if (packet == NULL) {
        cover_log(303);
        return 0x4008u;
    }

    uint32_t base = g_mesh_topology == 0 ? 28u : 33u;
    uint32_t control = cover_load_le32(packet + 18);
    uint32_t span = 4u * packet[15] - base;

    if (!(((control & 0x01000000u) != 0 && span > 3u) ||
          ((control & 0x00800000u) != 0 && span > 2u)))
        return 0x4010u;

    unsigned match_only = (unsigned)((uintptr_t)mode & 1u);
    if (match_only && match_addr == 0)
        return UINT32_MAX;

    const uint8_t *option = packet + base + 14u;
    uint8_t header[3];
    mesh_cover_copy(header, option, sizeof header);
    if (header[0] != 7)
        return 0x4011u;

    unsigned count = ((unsigned)header[1] | ((unsigned)header[2] << 8)) / 6u;
    const uint8_t *addresses = option + 3;
    volatile uint32_t *result = (volatile uint32_t *)(uintptr_t)result_addr;
    *result = 0;

    if (match_only) {
        const void *target = (const void *)(uintptr_t)match_addr;
        for (unsigned i = 0; i < count; ++i) {
            if (mesh_cover_compare(target, addresses + 6u * i, 6) == 0) {
                *result = 1;
                return 0;
            }
        }
        *result = 0;
        return 0;
    }

    uint32_t bits;
    unsigned i;
    for (i = 0; i < count; ++i) {
        if (esp_mesh_match_self(addresses + 6u * i) != 0)
            break;
    }
    bits = *result;
    if (i < count)
        bits |= 2u;
    *result = bits;
    if (count == 1 && (bits & 2u) != 0)
        return 0;

    struct cover_route_scratch route;
    for (i = 0; i < count; ++i) {
        const uint8_t *addr = addresses + 6u * i;
        if (esp_mesh_match_self(addr) != 0)
            continue;

        cover_lookup(addr, &route, 379, 381);
        if (cover_index_valid(route.index) ||
            (cover_index_valid(route.result.index) && route.result.slot != -1))
            break;
    }
    bits = *result;
    if (i < count)
        bits |= 4u;
    *result = bits;

    for (i = 0; i < count; ++i) {
        const uint8_t *addr = addresses + 6u * i;
        if (esp_mesh_match_self(addr) != 0)
            continue;

        cover_lookup(addr, &route, 396, 398);
        if (!cover_index_valid(route.index) &&
            !cover_index_valid(route.result.index) && route.result.slot == -1)
            break;
    }
    bits = *result;
    if (i < count)
        bits |= 8u;
    *result = bits;

    return 0;
}
