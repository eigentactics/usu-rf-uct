/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t u32_alias __attribute__((__may_alias__));

struct osi_funcs_prefix {
    unsigned char reserved[20];
    void (*lock)(void);
    void (*unlock)(void);
};

extern const struct osi_funcs_prefix *volatile r_osi_funcs_p;
extern unsigned char ke_env[];

extern void r_assert_err(const char *condition, const char *source, int line);
extern void r_assert_param(uint32_t size, uint32_t type,
                           const char *source, int line);
extern void r_platform_reset(uint32_t reason);
extern void r_ble_log_internal_x3(uint32_t id, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);

/*
 * The disassembly identifies the assertion source string only as .LC0.
 * Supply its exact contents in r_ke_malloc_assert_source at link time,
 * or define KE_MEM_ASSERT_SOURCE to the recovered string literal.
 */
#ifndef KE_MEM_ASSERT_SOURCE
extern const char r_ke_malloc_assert_source[] __asm__("w59_ke_mem_LC0");
#define KE_MEM_ASSERT_SOURCE r_ke_malloc_assert_source
#endif

static uint16_t load16(uintptr_t address)
{
    return *(const volatile u16_alias *)address;
}

static uint32_t load32(uintptr_t address)
{
    return *(const volatile u32_alias *)address;
}

static void store16(uintptr_t address, uint16_t value)
{
    *(volatile u16_alias *)address = value;
}

static void store32(uintptr_t address, uint32_t value)
{
    *(volatile u32_alias *)address = value;
}

void *r_ke_malloc(uint32_t size, uint8_t type)
{
    uint32_t needed = ((size + 3u) & ~UINT32_C(3)) + 4u;
    if (needed < 12u)
        needed = 12u;

    r_osi_funcs_p->lock();

    const uint32_t split_threshold = needed + 12u;
    uintptr_t best = 0;
    uintptr_t result = 0;

    for (uint32_t attempt = 0; attempt < 4u; ++attempt) {
        const uint32_t index = ((uint32_t)type + attempt) & 3u;
        uintptr_t block = load32((uintptr_t)ke_env + 24u + 4u * index);

        if (block == 0)
            r_assert_err(0, KE_MEM_ASSERT_SOURCE, 267);

        for (; block != 0; block = load32(block + 4u)) {
            if (load16(block) != UINT16_C(0xa55a))
                r_assert_err(0, KE_MEM_ASSERT_SOURCE, 272);

            const uint32_t span = load16(block + 2u);
            if (span < needed)
                continue;
            if (span < split_threshold && load32(block + 8u) == 0)
                continue;
            if (best == 0 || span < load16(best + 2u))
                best = block;
        }

        if (best != 0) {
            const uint32_t span = load16(best + 2u);
            if (span < split_threshold)
                needed = span;
            break;
        }
    }

    if (best == 0) {
        r_assert_param(size, type, KE_MEM_ASSERT_SOURCE, 336);
        r_platform_reset(UINT32_C(0xf2f2f2f2));
    } else {
        const uint32_t span = load16(best + 2u);
        const uint16_t allocated = (uint16_t)needed;

        if (span == needed) {
            if (load32(best + 8u) == 0)
                r_assert_err(0, KE_MEM_ASSERT_SOURCE, 348);

            const uintptr_t previous = load32(best + 8u);
            const uintptr_t next = load32(best + 4u);
            store32(previous + 4u, (uint32_t)next);
            if (next != 0)
                store32(next + 8u, (uint32_t)previous);
        } else {
            const uint16_t remaining = (uint16_t)(span - allocated);
            store16(best + 2u, remaining);
            best += remaining;
        }

        store16(best + 2u, allocated);
        store16(best, UINT16_C(0x8338));
        result = best + 4u;
    }

    r_osi_funcs_p->unlock();
    r_ble_log_internal_x3(UINT32_C(0x202a0234), size, (uint32_t)result, type);
    return (void *)result;
}
