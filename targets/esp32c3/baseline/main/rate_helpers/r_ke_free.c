/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];
extern void **r_plf_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*osi_fn)(uint32_t);
typedef uint32_t (*in_heap_fn)(uint32_t, void *);
typedef uint32_t (*assert_param_fn)(uint32_t, void *, const char *, uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

static const char ke_mem_file[] = "ke_mem.c";

static uint16_t load16(uintptr_t addr)
{
    return *(volatile alias_u16 *)addr;
}

static uint32_t load32(uintptr_t addr)
{
    return *(volatile alias_u32 *)addr;
}

static void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static void store32(uintptr_t addr, uint32_t value)
{
    *(volatile alias_u32 *)addr = value;
}

static uint32_t report_assert(uint32_t line)
{
    return ((assert_fn)r_plf_funcs_p[2])(0, ke_mem_file, line);
}

uint32_t r_ke_free(void *ptr)
{
    const uintptr_t payload = (uintptr_t)ptr;
    const uintptr_t block = payload - 4u;
    uintptr_t current;
    uintptr_t previous = 0;
    uint32_t heap = 0;

    if (ptr == 0)
        ((assert_param_fn)r_plf_funcs_p[3])(0, ptr, ke_mem_file, 411);

    /* Track the value in a0 at the indirect OSI calls. */
    uint32_t a0 = load16(block);
    if (a0 != 0x8338u)
        a0 = ((assert_param_fn)r_plf_funcs_p[3])(a0, ptr, ke_mem_file, 420);

    store16(block, 0xf00fu);
    const uint16_t size = load16(block + 2u);
    ((osi_fn)r_osi_funcs_p[5])(a0);

    for (;;) {
        a0 = ((in_heap_fn)r_modules_funcs_p[75])(heap, ptr);
        if (a0 != 0) {
            current = load32((uintptr_t)ke_env + 24u + 4u * heap);
            if (current != 0)
                break;
        } else if (++heap == 4u) {
            a0 = report_assert(452);
            goto append;
        }
    }

    if (current >= payload)
        a0 = report_assert(453);

    while (current != 0) {
        if (load16(current) != 0xa55au)
            a0 = report_assert(461);

        const uint16_t current_size = load16(current + 2u);
        if (current + current_size == block) {
            const uint16_t merged = (uint16_t)(current_size + size);
            uintptr_t next = load32(current + 4u);
            store16(current + 2u, merged);
            if (next == current + merged) {
                store16(current + 2u,
                        (uint16_t)(merged + load16(next + 2u)));
                next = load32(next + 4u);
                store32(current + 4u, next);
                if (next != 0)
                    store32(next + 8u, current);
            }
            goto finish;
        }

        if (block < current) {
            if (previous == 0)
                a0 = report_assert(488);

            store32(previous + 4u, block);
            store16(block, 0xa55au);
            store32(payload + 4u, previous);

            if (current == block + size) {
                store32(payload, load32(current + 4u));
                const uintptr_t next = load32(current + 4u);
                if (next != 0)
                    store32(next + 8u, block);
                store16(block + 2u,
                        (uint16_t)(size + load16(current + 2u)));
            } else {
                store32(payload, current);
                store32(current + 8u, block);
                store16(block + 2u, size);
            }
            goto finish;
        }

        previous = current;
        current = load32(current + 4u);
    }

append:
    store32(previous + 4u, block);
    store32(payload, 0);
    store32(payload + 4u, previous);
    store16(block + 2u, size);
    store16(block, 0xa55au);

finish:
    return ((osi_fn)r_osi_funcs_p[6])(a0);
}
