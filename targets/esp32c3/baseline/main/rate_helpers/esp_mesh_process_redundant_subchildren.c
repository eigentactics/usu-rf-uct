/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t mesh_route_table[80];
extern uint8_t g_mesh_conn[712];
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, int);
extern void mesh_free(void *, const char *, int);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_remove_nonassociated_children(uint32_t, void *, uint32_t);
extern uint8_t *mesh_pack_rmv_announcement(uint32_t, void *, uint32_t, uint32_t);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

/* Keep these as external calls even when their sizes are constant. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern void *mesh_fill(void *, int, size_t) __asm__("memset");
extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_query_fn)(void);

static const char mesh_tag[] = "mesh";
static const char route_file[] = "mesh_route.c";
static const char function_name[] = "esp_mesh_process_redundant_subchildren";

static const char alloc_fail_fmt[] =
    "I (%d) %s: %d<alloc>fail, removed child list, size:%d, heap:%d\n";
static const char self_fmt[] =
    "I (%d) %s: %d[idx:%d]%02x:%02x:%02x:%02x:%02x:%02x(self) unexpected, "
    "<self_child_cnt:%d, sub_child_cnt:%d>redundant_child_cnt:%d\n";
static const char remove_fmt[] =
    "I (%d) %s: %d[idx:%d]%02x:%02x:%02x:%02x:%02x:%02x should be removed, "
    "<self_child_cnt:%d, sub_child_cnt:%d>redundant_child_cnt:%d\n";
static const char tx_fmt[] =
    "I (%d) %s: [TX-RMV]sub-child:%02x:%02x:%02x:%02x:%02x:%02x, "
    "redundant_child_cnt:%d of cidx[%d]%02x:%02x:%02x:%02x:%02x:%02x\n";
static const char queue_fail_fmt[] =
    "E (%d) %s: [%s,%d] pandora\n\n";

#define MAC_ARGS(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

uint32_t esp_mesh_process_redundant_subchildren(void *child_index,
                                               void *subchildren,
                                               uint32_t subchild_count)
{
    const uint32_t index = (uint32_t)(uintptr_t)child_index;
    uint8_t *children = (uint8_t *)(uintptr_t)
        load_le32(mesh_route_table + 40u + 4u * index);
    const uint32_t child_count = load_le16(mesh_route_table + 2u * index);
    uint32_t remove_count = child_count;
    uint32_t result = 0;
    uint8_t *allocated = NULL;

    if (subchildren != NULL || subchild_count != 0) {
        const size_t size = 6u * child_count;
        allocated = mesh_malloc(size, function_name, 1298);
        if (allocated == NULL) {
            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    uint32_t time = ((mesh_query_fn)osi[85])();
                    uint32_t heap = ((mesh_query_fn)g_osi_funcs_p[46])();
                    log(3, mesh_tag, alloc_fail_fmt, time, mesh_tag,
                        1300, (int)size, heap);
                }
            }
            return 0x4007u;
        }

        remove_count = 0;
        for (uint32_t i = 0; i < child_count; ++i) {
            const uint8_t *address = children + 6u * i;
            int32_t j;

            for (j = 0; j < (int32_t)subchild_count; ++j) {
                const uint8_t *reported =
                    (const uint8_t *)subchildren + 6u * (uint32_t)j;
                if (mesh_compare(address, reported, 6) == 0)
                    break;
            }
            if (j < (int32_t)subchild_count)
                continue;

            mesh_copy(allocated + 6u * remove_count, address, 6);
            ++remove_count;

            uint32_t is_self = esp_mesh_match_self(address);
            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    uint32_t time = ((mesh_query_fn)osi[85])();
                    log(3, mesh_tag, is_self ? self_fmt : remove_fmt,
                        time, mesh_tag, is_self ? 1319 : 1324, i,
                        MAC_ARGS(address), child_count, subchild_count,
                        remove_count);
                }
            }
        }
        children = allocated;
    } else if (children == NULL) {
        return 0;
    }

    if (remove_count != 0) {
        if (*(const unsigned char *)&g_mesh_is_root != 0) {
            result = esp_mesh_remove_nonassociated_children(index, children,
                                                            remove_count);
        } else {
            const uint32_t topology = g_mesh_topology;
            const uint32_t limit = topology ? 162u : 139u;
            if (remove_count > limit)
                remove_count = limit;

            uint8_t *announcement =
                mesh_pack_rmv_announcement(index, NULL, remove_count, 0);
            if (announcement == NULL)
                return 0x4007u; /* The original skips cleanup on this path. */

            mesh_copy(announcement + (topology ? 10u : 153u), children,
                      6u * remove_count);

            if (g_log_level > 2) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    uint32_t time = ((mesh_query_fn)osi[85])();
                    const uint8_t *child = g_mesh_conn + 64u * index;
                    log(3, mesh_tag, tx_fmt, time, mesh_tag, MAC_ARGS(children),
                        remove_count, index, MAC_ARGS(child));
                }
            }

            _Alignas(8) uint32_t message[46];
            mesh_fill(message + 1, 0, 180);
            message[0] = 37;
            message[2] = index;
            if (esp_mesh_push_to_nwk_queue(message, 0) != 0) {
                void **osi = g_osi_funcs_p;
                if (osi != NULL && osi[83] != NULL) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    uint32_t time = ((mesh_query_fn)osi[85])();
                    log(1, mesh_tag, queue_fail_fmt, time, mesh_tag,
                        route_file, 1401);
                }
            }
        }
    }

    if (allocated != NULL)
        mesh_free(allocated, function_name, 1404);
    return result;
}
