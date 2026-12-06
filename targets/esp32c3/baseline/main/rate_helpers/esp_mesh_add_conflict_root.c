/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;
extern void *mesh_malloc(size_t size, const char *function, int line);

/* Keep these as external calls even when compiler builtins are enabled. */
extern void *mesh_memset_call(void *, int, size_t) __asm__("memset");
extern void *mesh_memcpy_call(void *, const void *, size_t) __asm__("memcpy");

typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_add_conflict_root(void *root, void *slot_out,
                                    void *unused2, void *unused3)
{
    static const char function[] = "esp_mesh_add_conflict_root";
    static const char tag[] = "mesh";
    static const char file[] = "mesh_quick.c";
    static const char alloc_error[] =
        "E (%d) %s: [%s,%d] <alloc>fail to malloc s_mesh_conflict_roots, size:%d\n";

    (void)unused2;
    (void)unused3;

    if (root == NULL || slot_out == NULL)
        return UINT32_MAX;

    if (s_mesh_conflict_roots == 0) {
        void *allocation = mesh_malloc(241, function, 0x12cb);
        s_mesh_conflict_roots = (uint32_t)(uintptr_t)allocation;

        if (allocation == NULL) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != NULL) {
                    uint32_t timestamp =
                        ((mesh_log_timestamp_fn)osi[340 / 4])();
                    log(1, tag, alloc_error, (int32_t)timestamp, tag,
                        file, 0x12cd, 241);
                }
            }
            return UINT32_MAX;
        }

        mesh_memset_call(allocation, 0, 241);
    }

    uint8_t *table = (uint8_t *)(uintptr_t)s_mesh_conflict_roots;
    const uint8_t *src = root;
    uint32_t *out = slot_out;

    *out = UINT32_MAX;

    for (uint32_t i = 0; i < 10; ++i) {
        uint8_t *entry = table + 24 * i;
        if ((entry[9] & 1u) != 0)
            continue;

        mesh_memset_call(entry + 13, 0, 12);
        mesh_memcpy_call(entry + 17, src + 4, 6);

        uint8_t flags = entry[9];
        entry[11] = 0;
        entry[12] = 0;
        entry[9] = (uint8_t)((flags & 1u) | 0x40u);
        entry[10] = (uint8_t)-100;

        uint64_t now = ((mesh_clock_fn)g_osi_funcs_p[264 / 4])();
        uint32_t lo = (uint32_t)now;
        uint32_t hi = (uint32_t)(now >> 32);

        entry[2] = (uint8_t)(lo >> 8);
        entry[3] = (uint8_t)(lo >> 16);
        entry[6] = (uint8_t)(hi >> 8);
        entry[7] = (uint8_t)(hi >> 16);
        entry[8] = (uint8_t)(hi >> 24);
        flags = entry[9];
        entry[1] = (uint8_t)lo;
        entry[4] = (uint8_t)(lo >> 24);
        entry[5] = (uint8_t)hi;
        entry[9] = (uint8_t)(flags | 1u);
        table[0] = (uint8_t)(table[0] + 1u);

        uint8_t first = src[0];
        uint8_t second = src[1];
        entry[13] = first;
        int previous = (int8_t)entry[23];
        entry[14] = second;
        int incoming = (int8_t)src[10];
        if (previous != 0)
            incoming = (13 * previous + 3 * incoming) / 16;
        entry[23] = (uint8_t)incoming;

        uint8_t third = src[2];
        uint8_t fourth = src[3];
        entry[15] = third;
        entry[16] = fourth;
        *out = i;
        return 0;
    }

    return UINT32_MAX;
}
