/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint8_t s_mesh_parent_candidate[184];
extern void **g_osi_funcs_p;
extern uint32_t ic_get_random(void);

extern int mesh_candidate_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");
extern void *mesh_candidate_memcpy(void *, const void *, size_t)
    __asm__("memcpy");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint64_t (*mesh_time_fn)(void);

static void store_u64_words(uint8_t *dst, uint64_t value)
{
    volatile alias_u32 *words = (volatile alias_u32 *)(void *)dst;
    words[0] = (uint32_t)value;
    words[1] = (uint32_t)(value >> 32);
}

uint32_t mesh_set_parent_candidate(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    if (arg0 == 0 || arg1 == 0)
        return 258;
    if (g_mesh_topology != 0 && arg2 == 0)
        return 258;

    const void *parent = (const void *)(uintptr_t)arg0;
    const uint8_t *ie = (const uint8_t *)(uintptr_t)arg1;
    uint8_t *candidate = s_mesh_parent_candidate;

    if (candidate[0] == 0 ||
        mesh_candidate_memcmp(parent, candidate + 4, 92) == 0) {
        uint64_t first = ((mesh_time_fn)g_osi_funcs_p[66])();
        void **osi = g_osi_funcs_p;
        store_u64_words(candidate + 160, first);

        uint64_t second = ((mesh_time_fn)osi[66])();
        store_u64_words(candidate + 176, second);

        uint32_t random = ic_get_random();
        store_u64_words(candidate + 168,
                        (random & UINT32_C(0x007fffff)) + UINT32_C(16000000));
    }

    candidate[0] = 1;
    mesh_candidate_memcpy(candidate + 4, parent, 92);

    if (g_mesh_topology == 0) {
        candidate[111] = ie[15];
    } else {
        const alias_u16 *src =
            (const alias_u16 *)(uintptr_t)(arg2 + UINT32_C(2));
        *(alias_u16 *)(void *)(candidate + 156) = *src;
    }

    candidate[113] = ie[17];
    return 0;
}
