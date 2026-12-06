/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t heap_u16 __attribute__((__may_alias__));
typedef uint32_t heap_u32 __attribute__((__may_alias__));

static uint16_t load16(uint32_t addr)
{
    return *(const volatile heap_u16 *)(uintptr_t)addr;
}

static uint32_t load32(uint32_t addr)
{
    return *(const volatile heap_u32 *)(uintptr_t)addr;
}

static void store16(uint32_t addr, uint16_t value)
{
    *(volatile heap_u16 *)(uintptr_t)addr = value;
}

static void store32(uint32_t addr, uint32_t value)
{
    *(volatile heap_u32 *)(uintptr_t)addr = value;
}

static const char source_file[] = "ke_mem.c";

static void report_assertion(uint32_t line)
{
    ((void (*)(uint32_t, const char *, uint32_t))r_plf_funcs_p[2])(
        0, source_file, line);
}

uint32_t r_ke_malloc(uint32_t size, uint32_t type)
{
    uint32_t needed = ((size + 3u) & ~UINT32_C(3)) + 4u;
    uint32_t best = 0;
    uint32_t result = 0;

    if (needed < 12u)
        needed = 12u;

    ((void (*)(void))r_osi_funcs_p[5])();

    for (uint32_t i = 0; i < 4u; ++i) {
        uint32_t slot = (type + i) & 3u;
        uint32_t node = load32((uint32_t)(uintptr_t)ke_env + 24u + 4u * slot);

        if (node == 0)
            report_assertion(267);

        uint32_t split_min = needed + 12u;
        while (node != 0) {
            if (load16(node) != 0xa55au)
                report_assertion(272);

            uint32_t block_size = load16(node + 2u);
            if (block_size >= needed &&
                (block_size >= split_min || load32(node + 8u) != 0) &&
                (best == 0 || block_size < load16(best + 2u))) {
                best = node;
            }

            node = load32(node + 4u);
        }

        if (best != 0) {
            uint32_t block_size = load16(best + 2u);
            if (block_size < needed + 12u)
                needed = block_size;
            break;
        }
    }

    if (best == 0) {
        ((void (*)(uint32_t, uint32_t, const char *, uint32_t))
             r_plf_funcs_p[3])(size, type, source_file, 336);
        ((void (*)(uint32_t))r_plf_funcs_p[1])(UINT32_C(0xf2f2f2f2));
    } else {
        uint32_t block_size = load16(best + 2u);
        uint16_t allocated_size = (uint16_t)needed;

        if (block_size == needed) {
            if (load32(best + 8u) == 0)
                report_assertion(348);

            uint32_t prev = load32(best + 8u);
            uint32_t next = load32(best + 4u);
            store32(prev + 4u, next);
            if (next != 0)
                store32(next + 8u, prev);
        } else {
            uint16_t remaining = (uint16_t)(block_size - allocated_size);
            store16(best + 2u, remaining);
            best += remaining;
        }

        store16(best + 2u, allocated_size);
        store16(best, 0x8338u);
        result = best + 4u;
    }

    ((void (*)(void))r_osi_funcs_p[6])();
    return result;
}
