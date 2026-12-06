/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_topology;
extern void *g_mesh_chain;
extern uint8_t g_mesh_ie[58];

extern void *monitor_copy(void *, const void *, size_t) __asm__("memcpy");
extern int monitor_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint32_t monitor_u32 __attribute__((__may_alias__));
typedef uint16_t monitor_u16 __attribute__((__may_alias__));
typedef uint32_t (*monitor_timestamp_fn)(void);
typedef void (*monitor_log_fn)(unsigned, const char *, const char *, ...);

static uint32_t monitor_null_argument(unsigned line)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh_parent.c";
    static const char format[] = "I (%d) %s: %s %u null args\n";

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            monitor_log_fn log = (monitor_log_fn)osi[83];
            if (log != NULL) {
                monitor_timestamp_fn timestamp = (monitor_timestamp_fn)osi[85];
                uint32_t now = timestamp();
                log(3u, tag, format, (int)now, tag, file, line);
            }
        }
    }
    return UINT32_C(0x4008);
}

uint32_t mesh_nwk_process_yield_roots_monitor(
    void *roots_arg, void *primary_addr, uint32_t secondary_addr,
    uint32_t output_addr)
{
    uint8_t *roots = roots_arg;

    if (roots == NULL)
        return monitor_null_argument(2793u);
    if (primary_addr == NULL)
        return monitor_null_argument(2794u);
    if (output_addr == 0)
        return monitor_null_argument(2795u);

    for (unsigned i = 0; i < 10u; ++i) {
        uint8_t *flags = roots + 1u + 7u * i;
        uint8_t addr[6];
        uint8_t last;

        if ((*flags & 5u) != 4u)
            continue;

        monitor_copy(addr, flags + 1, sizeof addr);
        last = addr[5];
        addr[5] = (uint8_t)(last - 1u);

        if (monitor_compare(addr, primary_addr, sizeof addr) != 0 &&
            (secondary_addr == 0 ||
             monitor_compare(addr, (const void *)(uintptr_t)secondary_addr,
                             sizeof addr) != 0))
            continue;

        addr[5] = last;
        *flags |= 1u;

        uint8_t *out = (uint8_t *)(uintptr_t)output_addr;
        *(monitor_u32 *)(void *)out = 26u;

        uint16_t layer;
        if (g_mesh_topology == 0) {
            layer = g_mesh_ie[15];
        } else {
            const unsigned char *chain_bytes =
                (const unsigned char *)&g_mesh_chain;
            layer = (uint16_t)(chain_bytes[2] |
                               ((uint16_t)chain_bytes[3] << 8));
        }

        *(monitor_u16 *)(void *)(out + 4) = layer;
        monitor_copy(out + 7, addr, sizeof addr);
        out[6] = 3u;
        break;
    }

    return 0;
}
