/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t mesh_route_table[80];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint16_t g_mesh_max_layer;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t size, const char *caller, int line);
extern void mesh_free(void *ptr, const char *caller, int line);
extern int esp_wifi_deauth_sta(uint16_t aid);
extern void esp_mesh_tx_tid_flush(void);

/* Preserve the library calls, including a zero-length copy. */
extern void *route_copy(void *, const void *, size_t) __asm__("memcpy");
extern int route_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t route_halfword __attribute__((__may_alias__));
typedef uint32_t route_word __attribute__((__may_alias__));

typedef void (*route_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*route_query_fn)(void);

static const char caller[] = "mesh_update_route_table";
static const char tag[] = "mesh";
static const char bad_index_fmt[] =
    "I (%d) %s: %d<route>error: cidx[%d] > the max[%d]\n";
static const char resize_fail_fmt[] =
    "I (%d) %s: %d<alloc>fail, update route table, cidx[%d], size:%d, heap:%d\n";
static const char new_fail_fmt[] =
    "I (%d) %s: %d<alloc>fail, new route table, cidx[%d], size:%d, heap:%d\n";
static const char disconnect_fmt[] =
    "I (%d) %s: %d<alloc>fail, disconnect aid:%d\n";

static void **load_osi(void)
{
    return *(void **volatile *)&g_osi_funcs_p;
}

static route_log_fn load_logger(void **osi)
{
    return osi ? (route_log_fn)osi[332 / 4] : (route_log_fn)0;
}

static uint16_t route_capacity_step(void)
{
    return g_mesh_topology ? 100 : g_mesh_max_layer;
}

static uint32_t allocation_failed(uint32_t cidx, size_t size, int resizing)
{
    if (g_log_level > 2u) {
        void **osi = load_osi();
        route_log_fn log = load_logger(osi);
        int log_disconnect = 1;

        if (log) {
            uint32_t stamp = ((route_query_fn)osi[340 / 4])();
            void **heap_osi = load_osi();
            uint32_t heap = ((route_query_fn)heap_osi[184 / 4])();

            log(3, tag, resizing ? resize_fail_fmt : new_fail_fmt,
                (int)stamp, tag, resizing ? 383 : 427,
                (int)cidx, (int)size, (int)heap);
            log_disconnect = g_log_level > 2u;
        }

        if (log_disconnect) {
            osi = load_osi();
            log = load_logger(osi);
            if (log) {
                uint32_t stamp = ((route_query_fn)osi[340 / 4])();
                log(3, tag, disconnect_fmt, (int)stamp, tag,
                    resizing ? 388 : 432, (int)(cidx + 1u));
            }
        }
    }

    esp_wifi_deauth_sta((uint16_t)(cidx + 1u));
    esp_mesh_tx_tid_flush();
    return UINT32_C(0x4007);
}

/*
 * The retail entry reads a1 and a2 as well as a0. Use three C parameters
 * to preserve that calling convention, while exporting the requested symbol.
 */
uint32_t route_update_entry(uint32_t cidx, uint32_t operation,
                            uint32_t compact)
    __asm__("mesh_update_route_table");

uint32_t route_update_entry(uint32_t cidx, uint32_t operation,
                            uint32_t compact)
{
    if ((int32_t)cidx < 0 || cidx >= g_mesh_ext_cfg[189]) {
        if (g_log_level > 2u) {
            void **osi = load_osi();
            route_log_fn log = load_logger(osi);
            if (log) {
                uint32_t stamp = ((route_query_fn)osi[340 / 4])();
                log(3, tag, bad_index_fmt, (int)stamp, tag, 364,
                    (int32_t)cidx, (int)g_mesh_ext_cfg[189]);
            }
        }
        return UINT32_MAX;
    }

    if (operation > 2u)
        return 0;

    volatile route_halfword *count_slot =
        (volatile route_halfword *)(mesh_route_table + 2u * cidx);
    volatile route_halfword *capacity_slot =
        (volatile route_halfword *)(mesh_route_table + 20u + 2u * cidx);
    volatile route_word *buffer_slot =
        (volatile route_word *)(mesh_route_table + 40u + 4u * cidx);

    if (operation == 1u) {
        void *old = (void *)(uintptr_t)*buffer_slot;
        if (old)
            mesh_free(old, caller, 450);
        *count_slot = 0;
        *capacity_slot = 0;
        *buffer_slot = 0;
        return 0;
    }

    uint16_t capacity;
    uint16_t count = 0;
    if (operation == 0u) {
        capacity = route_capacity_step();
    } else {
        capacity = *capacity_slot;
        if (*count_slot >= capacity)
            capacity = (uint16_t)(capacity + route_capacity_step());
    }

    size_t size = 6u * capacity;
    uint8_t *replacement =
        mesh_malloc(size, caller, operation == 2u ? 381 : 425);
    if (!replacement)
        return allocation_failed(cidx, size, operation == 2u);

    if (operation == 2u) {
        const uint8_t *old = (const uint8_t *)(uintptr_t)*buffer_slot;
        if (old) {
            count = *count_slot;
            if (!compact) {
                route_copy(replacement, old, 6u * count);
            } else {
                count = 0;
                for (uint32_t i = 0; i < *count_slot; ++i) {
                    const uint8_t *entry = old + 6u * i;
                    if (route_compare(entry, MESH_ZERO_ADDR, 6u) != 0) {
                        uint8_t *dest = replacement + 6u * count;
                        count = (uint16_t)(count + 1u);
                        route_copy(dest, entry, 6u);
                    }
                }
            }
            mesh_free((void *)(uintptr_t)*buffer_slot, caller, 411);
        }
    }

    *count_slot = count;
    *capacity_slot = capacity;
    *buffer_slot = (uint32_t)(uintptr_t)replacement;
    return 0;
}
