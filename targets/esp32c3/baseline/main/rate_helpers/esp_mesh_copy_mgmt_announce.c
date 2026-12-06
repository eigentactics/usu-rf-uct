/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint32_t g_mesh_rt_capacity;
extern uint16_t g_mesh_max_layer;
extern void **g_osi_funcs_p;

extern void *mesh_malloc(size_t, const char *, int);
extern void esp_mesh_tx_tid_flush(void);

/* Use a non-builtin C name to retain the external memcpy calls. */
extern void *mesh_copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_osi_query_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_route.c";
static const char announce_function[] = "esp_mesh_copy_mgmt_announce";

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static void write_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

/*
 * The disassembly consumes three incoming registers (a0, a1, and a2).
 * Export the requested symbol with that ABI rather than the one-argument
 * prototype, which cannot supply the payload and destination.
 */
uint32_t mesh_copy_mgmt_announce_impl(const uint8_t *type,
                                     const uint8_t *payload,
                                     uint8_t *dst)
    __asm__("esp_mesh_copy_mgmt_announce");

uint32_t mesh_copy_mgmt_announce_impl(const uint8_t *type,
                                     const uint8_t *payload,
                                     uint8_t *dst)
{
    if (!type || !payload || !dst) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi && osi[83]) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                uint32_t timestamp = ((mesh_osi_query_fn)osi[85])();
                int line = !type ? 1205 : !payload ? 1206 : 1207;

                log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                    (int)timestamp, mesh_tag, mesh_file, (unsigned)line);
            }
        }
        return 0x4008u;
    }

    unsigned kind = type[0];
    if (kind < 3 || kind > 5)
        return 0x4008u;

    dst[0] = (uint8_t)kind;
    dst[1] = 0;
    dst[2] = 0;
    dst[3] = 0;

    uint32_t topology = g_mesh_topology;
    if (kind == 3) {
        mesh_copy_bytes(dst + 20, payload, topology == 0 ? 154 : 12);
        return 0;
    }

    size_t header_size = topology == 0 ? 153 : 10;
    mesh_copy_bytes(dst + 20, payload, header_size);

    unsigned count = read_le16(dst + 20 + header_size - 2);
    unsigned depth = topology == 0 ? dst[20] : read_le16(dst + 20);

    if (count == 0 || (int32_t)g_mesh_rt_capacity < (int32_t)count) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_osi_query_fn)osi[85])();

            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] [ANNOUNCE]receive announcement, "
                "invalid sub_child_cnt:%d from child "
                "%02x:%02x:%02x:%02x:%02x:%02x, depth:%d(max layer:%d)\n",
                (int)timestamp, mesh_tag, mesh_file, 1244, (int)count,
                (unsigned)dst[14], (unsigned)dst[15], (unsigned)dst[16],
                (unsigned)dst[17], (unsigned)dst[18], (unsigned)dst[19],
                (int)depth, (int)g_mesh_max_layer);
        }
        return UINT32_MAX;
    }

    size_t size = 6u * count;
    void *children = mesh_malloc(size, announce_function, 1252);
    if (!children) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            uint32_t timestamp = ((mesh_osi_query_fn)osi[85])();
            unsigned max_layer = g_mesh_max_layer;
            mesh_osi_query_fn heap_size = (mesh_osi_query_fn)g_osi_funcs_p[46];
            unsigned mac0 = dst[14], mac1 = dst[15], mac2 = dst[16];
            unsigned mac3 = dst[17], mac4 = dst[18], mac5 = dst[19];
            uint32_t heap = heap_size();

            log(2, mesh_tag,
                "W (%d) %s: [%s,%d] <alloc>fail, remove announce from child "
                "%02x:%02x:%02x:%02x:%02x:%02x, depth:%d(max layer:%d), "
                "size:%d, heap:%d\n",
                (int)timestamp, mesh_tag, mesh_file, 1254,
                mac0, mac1, mac2, mac3, mac4, mac5,
                (int)depth, (int)max_layer, (int)size, (int)heap);
        }
        esp_mesh_tx_tid_flush();
        return UINT32_MAX;
    }

    mesh_copy_bytes(children, payload + header_size, size);
    write_le32(dst + (g_mesh_topology == 0 ? 173 : 30),
               (uint32_t)(uintptr_t)children);
    return 0;
}
