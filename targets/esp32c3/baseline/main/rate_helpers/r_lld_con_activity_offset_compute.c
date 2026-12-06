/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint16_t read_u16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static uint32_t read_u32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

uint32_t r_lld_con_activity_offset_compute(uint32_t link_id,
                                           uint32_t event_count,
                                           uint32_t interval,
                                           uint32_t offset,
                                           uint32_t use_correction)
{
    uint32_t count = 0;
    uint32_t step = 0;
    uint32_t anchor = 0;
    uint32_t correction = 0;

    uint32_t token = ((uint32_t (*)(void))r_osi_funcs_p[5])();

    uintptr_t env = read_u32((uintptr_t)lld_con_env + (link_id << 2));
    if (env != 0) {
        count = read_u16(env + 124);
        count = (uint16_t)(count + read_u16(env + 126));
        step = read_u32(env + 100);
        anchor = read_u32(env + 72);
        if (use_correction != 0)
            correction = read_u16(env + 110);
    }

    ((void (*)(uint32_t))r_osi_funcs_p[6])(token);

    uint32_t delta = count - event_count;
    if ((int32_t)delta <= 32768)
        delta = 0u - delta;
    delta = (delta & 0xffffu) ^ 0x8000u;
    delta -= 0x8000u;

    uint32_t position =
        (anchor - (offset << 1) + delta * step) & 0x0fffffffu;
    uint32_t period = (uint16_t)(interval << 2);

    if (period == 0)
        ((void (*)(int, const char *, int))r_plf_funcs_p[2])(0, "lld_con.c", 148);

    /* RV32 REMU returns the dividend when the divisor is zero. */
    uint32_t remainder = period ? position % period : position;
    uint32_t distance = remainder ? period - remainder : 0;
    uint32_t result = distance * 625u - correction;

    result = (int32_t)result < 0 ? result - 1u : result + 1u;
    return (result >> 1) | (result & UINT32_C(0x80000000));
}
