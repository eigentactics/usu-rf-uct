/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t esp_mesh_match_self(const void *address);

/* Keep this as a call to the linked memcpy, not an inlined copy. */
extern void *mesh_forwarding_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static void mesh_forwarding_log_error(unsigned line)
{
    static const char tag[] = "mesh";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2u)
        return;

    osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    log = (mesh_log_fn)osi[83];
    timestamp = ((mesh_timestamp_fn)osi[85])();

    if (line == 0u) {
        log(3u, tag, "I (%d) %s: mesh is not started\n",
            (int)timestamp, tag);
    } else {
        log(3u, tag, "I (%d) %s: %s %u null args\n",
            (int)timestamp, tag, "mesh_main.c", line);
    }
}

uint32_t mesh_remove_myself_from_forwarding(void *length_arg,
                                            void *forwarding,
                                            uint32_t output_addr)
{
    const uint8_t *src;
    uint8_t *dst;
    uint32_t count;
    uint32_t kept = 0;

    if (!g_is_mesh_started) {
        mesh_forwarding_log_error(0u);
        return 0x4004u;
    }

    if (forwarding == NULL) {
        mesh_forwarding_log_error(420u);
        return 0x4008u;
    }

    if (output_addr == 0u) {
        mesh_forwarding_log_error(421u);
        return 0x4008u;
    }

    count = (uint32_t)(uintptr_t)length_arg / 6u;
    src = (const uint8_t *)forwarding;
    dst = (uint8_t *)(uintptr_t)output_addr;

    for (uint32_t i = 0; i < count; ++i) {
        const uint8_t *address = src + 6u * i;
        if (esp_mesh_match_self(address) == 0u) {
            mesh_forwarding_memcpy(dst + 6u * kept, address, 6u);
            ++kept;
        }
    }

    return 0u;
}
