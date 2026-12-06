/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t MESH_ZERO_ADDR[6];

extern void *mesh_malloc(size_t size, const char *function, int line);
extern void mesh_free(void *ptr, const char *function, int line);

/* Preserve the library calls even when compiling with built-ins enabled. */
extern int group_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *group_memset(void *, int, size_t) __asm__("memset");
extern void *group_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef struct __attribute__((__may_alias__)) {
    uint32_t count;
    uint8_t *entries;
} group_list;

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static void group_log(unsigned level, const char *format, unsigned line)
{
    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    if (log == NULL)
        return;

    uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
    static const char tag[] = "mesh";
    log(level, tag, format, timestamp, tag, "mesh.c", line);
}

static uint32_t group_delete_impl(group_list *list, const uint8_t *address)
    __attribute__((__used__, __noinline__));

static uint32_t group_delete_impl(group_list *list, const uint8_t *address)
{
    static const char function[] = "esp_mesh_delete_group_addr";

    if (list == NULL || address == NULL) {
        if (g_log_level > 2)
            group_log(3, "I (%d) %s: %s %u null args\n",
                      list == NULL ? 0xa5a : 0xa5b);
        return 0x4008;
    }

    int32_t initial_count = (int32_t)list->count;
    for (int32_t i = 0; i < initial_count; ++i) {
        uint8_t *entry = list->entries + (uint32_t)i * 6u;
        if (group_memcmp(entry, address, 6) != 0)
            continue;

        group_memset(entry, 0, 6);

        uint8_t *replacement = NULL;
        uint32_t copied = 0;
        uint32_t count = list->count;
        if (count != 1) {
            replacement = mesh_malloc((count - 1u) * 6u, function, 0xa6f);
            if (replacement == NULL)
                return 0x4007;

            uint8_t *dest = replacement;
            for (int32_t j = 0; j < (int32_t)list->count; ++j) {
                const uint8_t *source = list->entries + (uint32_t)j * 6u;
                if (group_memcmp(source, MESH_ZERO_ADDR, 6) != 0) {
                    group_memcpy(dest, source, 6);
                    ++copied;
                    dest += 6;
                }
            }
        }

        mesh_free(list->entries, function, 0xa7e);
        count = list->count - 1u;
        list->entries = replacement;
        list->count = count;

        if (count != copied)
            group_log(1, "E (%d) %s: [%s,%d] pandora\n\n", 0xa81);
        return 0;
    }

    return 0;
}

/*
 * The requested declaration exposes only a0, but the original RV32 entry
 * also reads the address pointer from a1. Preserve both incoming registers
 * at the entry point; a one-argument C call does not supply that pointer.
 */
__attribute__((__naked__))
uint32_t esp_mesh_delete_group_addr(uint32_t list_addr __attribute__((__unused__)))
{
    __asm__("tail group_delete_impl");
}
