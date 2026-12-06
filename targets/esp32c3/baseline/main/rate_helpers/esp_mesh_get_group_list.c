/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t s_mesh_group_addr[8];

typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static uint32_t mesh_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_get_group_list(void *groups, void *capacity,
                                 uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (groups == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[83] != NULL) {
                static const char tag[] = "mesh";
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                mesh_log_timestamp_fn timestamp = (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();

                log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                          (int32_t)now, tag, "mesh.c", 2736u);
            }
        }
        return 0x4008u;
    }

    if (capacity == NULL)
        return 0x4008u;

    int32_t requested = (int32_t)(uintptr_t)capacity;
    int32_t available = (int32_t)mesh_load_le32(s_mesh_group_addr);
    uint8_t count = (uint8_t)(requested < available ? requested : available);
    const void *source =
        (const void *)(uintptr_t)mesh_load_le32(s_mesh_group_addr + 4);

    memcpy(groups, source, (size_t)count * 6u);
    return 0;
}
