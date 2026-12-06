/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

static uint16_t mesh_option_load16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t mesh_option_load32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint32_t mesh_option_null_arg(unsigned line)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi != NULL) {
            mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];

            if (write_log != NULL) {
                mesh_log_timestamp_fn timestamp =
                    (mesh_log_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                static const char tag[] = "mesh";

                write_log(3u, tag, "I (%d) %s: %s %u null args\n",
                          (int)now, tag, "mesh.c", line);
            }
        }
    }

    return UINT32_C(0x4008);
}

uint32_t mesh_recv_add_option(void *options, void *length_arg,
                              uint32_t descriptors_arg, uint32_t count_arg)
{
    const uint8_t *option = (const uint8_t *)options;
    const uint8_t *descriptors;
    uint32_t remaining;
    int32_t count;

    if (option == NULL)
        return mesh_option_null_arg(1204u);
    if (length_arg == NULL || count_arg == 0)
        return UINT32_MAX;

    remaining = (uint32_t)(uintptr_t)length_arg;
    descriptors = (const uint8_t *)(uintptr_t)descriptors_arg;
    count = (int32_t)count_arg;

    for (int32_t i = 0; i < count; ++i) {
        const uint8_t *entry = descriptors + (uint32_t)i * 7u;

        if (mesh_option_load32(entry + 3) == 0)
            return mesh_option_null_arg(1209u);
    }

    do {
        uint32_t stride;

        if (option[0] == 8u) {
            for (int32_t i = 0; i < count; ++i) {
                const uint8_t *entry = descriptors + (uint32_t)i * 7u;
                uint32_t destination;

                if (entry[0] != 8u || mesh_option_load16(entry + 1) == 0)
                    continue;

                destination = mesh_option_load32(entry + 3);
                if (destination != 0) {
                    uint16_t limit = mesh_option_load16(descriptors + 1);
                    uint16_t length = mesh_option_load16(option + 1);

                    memcpy((void *)(uintptr_t)destination, option + 3,
                           length < limit ? length : limit);
                }
            }
        }

        stride = (uint32_t)mesh_option_load16(option + 1) + 3u;
        remaining -= stride;
        option = (const uint8_t *)((uintptr_t)option + stride);
    } while ((int32_t)remaining > 3);

    return 0;
}
