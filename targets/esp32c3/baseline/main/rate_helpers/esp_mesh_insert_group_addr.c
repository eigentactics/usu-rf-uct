/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void *mesh_malloc(size_t, const char *, unsigned);
extern void mesh_free(void *, const char *, unsigned);

typedef struct __attribute__((__may_alias__)) {
    uint32_t count;
    uint8_t *addresses;
} mesh_group_list;

static const char insert_name[] = "esp_mesh_insert_group_addr";
static const char log_tag[] = "mesh";
static const char log_file[] = "mesh.c";
static const char log_format[] = "I (%d) %s: %s %u null args\n";

static uint32_t report_null_arg(unsigned line)
{
    typedef void (*log_fn)(unsigned, const char *, const char *, ...);
    typedef uint32_t (*timestamp_fn)(void);

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            log_fn log_write = (log_fn)osi[83];
            if (log_write != NULL) {
                uint32_t timestamp = ((timestamp_fn)osi[85])();
                log_write(3u, log_tag, log_format,
                          timestamp, log_tag, log_file, line);
            }
        }
    }

    return 0x4008u;
}

uint32_t esp_mesh_insert_group_addr(void *list_arg, void *address,
                                   uint32_t arg2, uint32_t arg3)
{
    (void)arg2;
    (void)arg3;

    if (list_arg == NULL)
        return report_null_arg(0xa3bu);
    if (address == NULL)
        return report_null_arg(0xa3cu);

    mesh_group_list *list = list_arg;
    uint32_t initial_count = list->count;

    /* Keep these as external calls, including the fixed-size address copy. */
    int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

    for (int32_t i = 0; i < (int32_t)initial_count; ++i) {
        if (compare_bytes(list->addresses + (uint32_t)i * 6u, address, 6u) == 0)
            return 0;
    }

    uint8_t *new_addresses =
        mesh_malloc((initial_count + 1u) * 6u, insert_name, 0xa48u);
    if (new_addresses == NULL)
        return 0x4007u;

    uint32_t count = list->count;
    if (count != 0u && list->addresses != NULL) {
        copy_bytes(new_addresses, list->addresses, count * 6u);
        mesh_free(list->addresses, insert_name, 0xa4du);
    }

    copy_bytes(new_addresses + list->count * 6u, address, 6u);
    count = list->count;
    list->addresses = new_addresses;
    list->count = count + 1u;
    return 0;
}
