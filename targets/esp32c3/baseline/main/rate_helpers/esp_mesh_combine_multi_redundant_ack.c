/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_multi_recv_ack[240];
extern uint32_t g_mesh_rt_capacity;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t size, const char *caller, int line);
extern void mesh_free(void *ptr, const char *caller, int line);

typedef void (*mesh_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*mesh_osi_u32_fn)(void);
typedef uint64_t (*mesh_osi_u64_fn)(void);

static const char caller_name[] = "esp_mesh_combine_multi_redundant_ack";
static const char mesh_tag[] = "mesh";
static const char source_file[] = "mesh_route.c";

static uint16_t load_u16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_u32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store_u16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store_u32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

uint32_t esp_mesh_combine_multi_redundant_ack(
    void *packet_index_arg, void *flag_arg, uint32_t child_index,
    uint32_t child_address, uint32_t incoming_addresses, uint32_t incoming_count)
{
    const uint32_t packet_index = (uint32_t)(uintptr_t)packet_index_arg;
    const uint32_t flag = (uint32_t)(uintptr_t)flag_arg;
    const uint8_t *child = (const uint8_t *)(uintptr_t)child_address;
    uint8_t *entry = mesh_multi_recv_ack + 24u * child_index;

    /* Keep the library calls even when the compiler could inline them. */
    int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;
    void *(*volatile clear_bytes)(void *, int, size_t) = memset;
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

    if (compare_bytes(entry, child, 6) != 0) {
        mesh_free((void *)(uintptr_t)load_u32(entry + 8), caller_name, 1427);
        clear_bytes(entry, 0, 24);
        copy_bytes(entry, child, 6);

        void *addresses = mesh_malloc(6u * g_mesh_rt_capacity, caller_name, 1433);
        store_u32(entry + 8, (uint32_t)(uintptr_t)addresses);

        if (addresses == NULL && g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t log_time = ((mesh_osi_u32_fn)osi[85])();
                osi = g_osi_funcs_p;
                uint32_t capacity = g_mesh_rt_capacity;
                uint32_t heap = ((mesh_osi_u32_fn)osi[46])();

                log(3, mesh_tag,
                    "I (%d) %s: %d<alloc>fail, mesh_rt_capacity:%d, size:%d, heap:%d\n",
                    (int32_t)log_time, mesh_tag, 1435, (int32_t)capacity,
                    (int32_t)(6u * capacity), (int32_t)heap);
            }
        }
    }

    if (packet_index != 127u &&
        (int32_t)(packet_index - (entry[6] & 127u)) > 1) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t log_time = ((mesh_osi_u32_fn)osi[85])();

            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] <routing table>pidx:%d(loss), "
                "new coming pidx:%d(more:%d), sub-children from "
                "%02x:%02x:%02x:%02x:%02x:%02x(cidx:%d), sub_child_cnt:%d/%d\n",
                (int32_t)log_time, mesh_tag, source_file, 1442,
                (int)(entry[6] & 127u), (int32_t)packet_index, (int32_t)flag,
                (unsigned)child[0], (unsigned)child[1], (unsigned)child[2],
                (unsigned)child[3], (unsigned)child[4], (unsigned)child[5],
                (int32_t)child_index, (int32_t)incoming_count,
                (int)load_u16(entry + 12));
        }

        if ((entry[6] & 127u) != 0u) {
            mesh_free((void *)(uintptr_t)load_u32(entry + 8), caller_name, 1454);
            clear_bytes(entry, 0, 24);
        }
        return 0;
    }

    entry[6] = (uint8_t)((packet_index & 127u) | (flag << 7));
    uint32_t dest = load_u32(entry + 8) + 6u * load_u16(entry + 12);
    copy_bytes((void *)(uintptr_t)dest,
               (const void *)(uintptr_t)incoming_addresses, 6u * incoming_count);
    store_u16(entry + 12, (uint16_t)(load_u16(entry + 12) + incoming_count));

    uint64_t timestamp = ((mesh_osi_u64_fn)g_osi_funcs_p[66])();
    uint32_t log_level = g_log_level;
    store_u32(entry + 16, (uint32_t)timestamp);
    store_u32(entry + 20, (uint32_t)(timestamp >> 32));

    if (log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t log_time = ((mesh_osi_u32_fn)osi[85])();

            log(3, mesh_tag,
                "I (%d) %s: <routing table>pidx:%d(more:%d), sub-children from "
                "%02x:%02x:%02x:%02x:%02x:%02x(cidx:%d), sub_child_cnt:%d/%d\n",
                (int32_t)log_time, mesh_tag, (int32_t)packet_index, (int32_t)flag,
                (unsigned)child[0], (unsigned)child[1], (unsigned)child[2],
                (unsigned)child[3], (unsigned)child[4], (unsigned)child[5],
                (int32_t)child_index, (int32_t)incoming_count,
                (int)load_u16(entry + 12));
        }
    }

    return 0;
}
