/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint32_t g_mesh_topology;
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;

/* Use ordinary external calls rather than compiler built-ins. */
extern void *mesh_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mesh_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef uint16_t mesh_halfword __attribute__((__may_alias__));

static uint32_t mesh_yield_null_arg(unsigned line)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh_parent.c";
    static const char format[] = "I (%d) %s: %s %u null args\n";

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != NULL) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            if (log != NULL) {
                uint32_t timestamp = ((mesh_timestamp_fn)osi[85])();
                log(3u, tag, format, (int32_t)timestamp, tag, file, line);
            }
        }
    }

    return 0x4008u;
}

uint32_t mesh_nwk_process_yield_roots_announce(void *roots_arg,
                                             void *announce_arg,
                                             uint32_t result_addr,
                                             uint32_t unused)
{
    (void)unused;

    if (roots_arg == NULL)
        return mesh_yield_null_arg(2716u);
    if (announce_arg == NULL)
        return mesh_yield_null_arg(2717u);
    if (result_addr == 0)
        return mesh_yield_null_arg(2718u);

    uint8_t *roots = roots_arg;
    const uint8_t *announce = announce_arg;
    uint8_t *result = (uint8_t *)(uintptr_t)result_addr;
    const uint32_t topology = g_mesh_topology;
    unsigned count = announce[20];
    const uint8_t *addresses = announce + 21;

    if (topology != 0) {
        count |= (unsigned)announce[21] << 8;
        ++addresses;
    }

    _Alignas(8) uint8_t address[6];

    for (unsigned i = 0; i < 10u; ++i) {
        uint8_t *entry = roots + 1u + 7u * i;
        if ((entry[0] & 5u) != 4u)
            continue;

        mesh_copy(address, entry + 1, sizeof address);
        if (mesh_compare(address, MESH_ZERO_ADDR, sizeof address) == 0)
            continue;

        const uint8_t last = address[5];
        address[5] = (uint8_t)(last - 1u);

        for (unsigned j = 0; j < count; ++j) {
            if (topology != 0 && j != 0)
                break;
            if (mesh_compare(address, addresses + 6u * j, sizeof address) != 0)
                continue;

            address[5] = last;
            entry[0] |= 1u;
            *(mesh_word *)(void *)result = 26u;

            uint16_t layer;
            if (topology == 0) {
                layer = g_mesh_ie[15];
            } else {
                /* Read bytes 2–3 of the symbol itself, not its pointee. */
                const uint8_t *chain = (const uint8_t *)&g_mesh_chain;
                layer = *(const mesh_halfword *)(const void *)(chain + 2);
            }
            *(mesh_halfword *)(void *)(result + 4) = layer;
            mesh_copy(result + 7, address, sizeof address);
            result[6] = 2u;
            return 0;
        }

        address[5] = last;
    }

    return 0;
}
