/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

/* Keep both copies as external calls, including the zero-length case. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t (*mesh_timestamp_fn)(uint32_t);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const struct {
    char tag[8];
    char started_format[32];
    char file[8];
    char null_format[28];
} mesh_option_log_strings = {
    "mesh",
    "I (%d) %s: mesh is not started\n",
    "mesh.c",
    "I (%d) %s: %s %u null args\n"
};

static uint32_t mesh_option_invalid(unsigned line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
            if (log != NULL) {
                mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[340 / 4];
                uint32_t now = timestamp(UINT32_C(0x4008));
                log(3, mesh_option_log_strings.tag,
                    mesh_option_log_strings.null_format, now,
                    mesh_option_log_strings.tag, mesh_option_log_strings.file,
                    line);
            }
        }
    }

    return UINT32_C(0x4008);
}

static uint32_t mesh_add_option_impl(uint32_t source, int32_t count,
                                     uint32_t destination)
    __attribute__((used, noinline));

static uint32_t mesh_add_option_impl(uint32_t source, int32_t count,
                                     uint32_t destination)
{
    uint32_t offset = 0;

    if (source == 0)
        return mesh_option_invalid(619);
    if (destination == 0)
        return mesh_option_invalid(620);
    if (count == 0)
        return UINT32_MAX;

    for (int32_t i = 0; i < count; ++i, source += 7) {
        const uint8_t *record = (const uint8_t *)(uintptr_t)source;
        uint8_t type = record[0];

        if (type == 0 || type > 8)
            return UINT32_C(0x4011);

        mesh_copy((void *)(uintptr_t)(destination + offset), record, 3);
        offset += 3;

        uint32_t payload = (uint32_t)record[3]
                         | ((uint32_t)record[4] << 8)
                         | ((uint32_t)record[5] << 16)
                         | ((uint32_t)record[6] << 24);
        uint32_t length = (uint32_t)record[1] | ((uint32_t)record[2] << 8);

        mesh_copy((void *)(uintptr_t)(destination + offset),
                  (const void *)(uintptr_t)payload, length);

        /* The second copy can change the source record's length bytes. */
        offset += (uint32_t)record[1] | ((uint32_t)record[2] << 8);
    }

    return 0;
}

/* The retail entry point also consumes the incoming a1 and a2 registers. */
__attribute__((naked))
uint32_t mesh_add_option(uint32_t source __attribute__((unused)))
{
    __asm__("tail mesh_add_option_impl");
}
