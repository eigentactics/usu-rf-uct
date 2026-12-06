/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*slice_callback)(void *, uint32_t, uint32_t, uint32_t);

static const char slice_source_file[]
    __asm__("r_sch_slice_per_add_source_file") __attribute__((used)) =
    "sch_slice.c";

/*
 * If the diagnostic returns, the original tail call forwards the argument
 * registers as left by that diagnostic. Keep this path in assembly so C
 * does not impose a value on those registers between the two calls.
 */
static uint32_t __attribute__((naked, noipa))
slice_bad_kind(void *kind, uint32_t index, uint32_t period, uint32_t duration)
{
    __asm__(
        "la   a5, r_plf_funcs_p\n\t"
        "lw   a5, 0(a5)\n\t"
        "addi sp, sp, -16\n\t"
        "la   a1, r_sch_slice_per_add_source_file\n\t"
        "lw   a5, 8(a5)\n\t"
        "sw   ra, 12(sp)\n\t"
        "li   a2, 541\n\t"
        "li   a0, 0\n\t"
        "jalr ra, 0(a5)\n\t"
        "la   a5, r_ip_funcs_p\n\t"
        "lw   a5, 0(a5)\n\t"
        "lw   ra, 12(sp)\n\t"
        "lw   a5, 1820(a5)\n\t"
        "addi sp, sp, 16\n\t"
        "jr   a5\n\t"
    );
}

uint32_t r_sch_slice_per_add(void *kind, uint32_t index,
                             uint32_t period, uint32_t duration)
{
    if ((uint32_t)(uintptr_t)kind - UINT32_C(3) > UINT32_C(1))
        return slice_bad_kind(kind, index, period, duration);

    uintptr_t base = (uintptr_t)sch_slice_env;
    uintptr_t slot = base + (index << 3);
    volatile alias_u32 *mask = (volatile alias_u32 *)(base + 8u);

    *(volatile alias_u16 *)(slot + 16u) = (uint16_t)duration;
    uint32_t old_mask = *mask;
    *(volatile alias_u32 *)(slot + 12u) = period;
    *mask = old_mask | (UINT32_C(1) << (index & 31u));

    slice_callback callback = (slice_callback)r_ip_funcs_p[455];
    return callback((void *)slot, index, period, old_mask);
}
