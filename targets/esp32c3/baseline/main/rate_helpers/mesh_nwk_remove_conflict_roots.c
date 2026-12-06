/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern int mesh_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);

uint32_t mesh_nwk_remove_conflict_roots(void *addr, void *roots,
                                       uint32_t arg2, uint32_t arg3)
{
    (void)arg2;
    (void)arg3;

    if (addr == NULL || roots == NULL) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    static const char format[] = "I (%d) %s: %s %u null args\n";
                    static const char file[] = "mesh_parent.c";
                    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                    log_write(3u, tag, format, timestamp, tag, file,
                              addr == NULL ? 2521u : 2522u);
                }
            }
        }
        return 0x4008u;
    }

    uint8_t *table = roots;
    for (unsigned i = 0; i < 10u; ++i) {
        uint8_t *entry = table + 1u + 7u * i;
        uint8_t flags = entry[0];
        if ((flags & 4u) != 0 && mesh_memcmp(entry + 1, addr, 6) == 0) {
            entry[0] = (uint8_t)(flags & ~4u);
            table[0] = (uint8_t)(table[0] - 1u);
            return 0u;
        }
    }

    return 0u;
}
