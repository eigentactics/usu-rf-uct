/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_plan_env[];

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline uint32_t rv_remu(uint32_t dividend, uint32_t divisor)
{
    return divisor ? dividend % divisor : dividend;
}

uint32_t r_sch_plan_position_range_compute(void *handle, uint32_t mode,
                                           uint32_t interval, uint32_t duration,
                                           void *lower, void *upper)
{
    if (interval == 0 || duration == 0)
        return 1;

    uint32_t lo = load16((uintptr_t)lower);
    const uint32_t hi = load16((uintptr_t)upper);
    if (hi < lo)
        return 1;

    const uintptr_t head = load32((uintptr_t)sch_plan_env);
    const uint32_t initial_span = (uint16_t)(interval - duration);
    const uint32_t duration_last = (uint16_t)(duration - 1u);
    const uint32_t id = (uint16_t)(uintptr_t)handle;
    uint32_t span = initial_span;
    uintptr_t node = head;
    uint32_t result = 0;

    while (node != 0 && lo <= hi && mode != 255u) {
        const uint32_t node_interval = load32(node + 4u);
        if (node_interval != 0) {
            const uint32_t node_duration = load32(node + 12u);
            if (node_duration != 0 && (load16(node + 20u) & 127u) != id) {
                const uint32_t period =
                    node_interval < interval ? node_interval : interval;
                const uint32_t period16 = (uint16_t)period;

                if (period < duration + node_duration) {
                    result = 3;
                    break;
                }

                if (rv_remu(interval, period16) == 0 &&
                    node_interval % period == 0) {
                    const uint32_t phase = rv_remu(lo, period16);
                    const uint32_t start =
                        (load32(node + 8u) + period - phase) % period;
                    const uint32_t end =
                        (uint16_t)((node_duration - 1u + start) % period);
                    const uint32_t start16 = (uint16_t)start;

                    if (start16 <= duration_last || end < start16) {
                        lo = (uint16_t)(lo + 1u + end);
                        node = head;
                        span = initial_span;
                        continue;
                    }

                    /* Flip the sign bits to reproduce RV32 signed ordering. */
                    if ((start ^ UINT32_C(0x80000000)) <
                        ((span + duration) ^ UINT32_C(0x80000000)))
                        span = (uint16_t)(start16 - duration);
                }
            }
        }
        node = load32(node);
    }

    if (lo >= hi)
        return 3;

    uint32_t remaining = hi - lo;
    if (span < remaining)
        remaining = span;

    lo %= interval;
    store16((uintptr_t)lower, (uint16_t)lo);
    store16((uintptr_t)upper, (uint16_t)(lo + remaining));
    return result;
}
