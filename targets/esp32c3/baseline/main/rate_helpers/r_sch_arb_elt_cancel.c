/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_arb_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) arb_word;
typedef uint16_t __attribute__((__may_alias__)) arb_halfword;

typedef uint32_t (*arb_call1)(uint32_t);
typedef uint32_t (*arb_call2)(uint32_t, uint32_t);
typedef uint32_t (*arb_call3)(uint32_t, uint32_t, uint32_t);

static inline uint32_t arb_load_word(uint32_t address)
{
    return *(const volatile arb_word *)(uintptr_t)address;
}

static inline uint16_t arb_load_flags(uint32_t element)
{
    return *(const volatile arb_halfword *)(uintptr_t)(element + 20u);
}

uint32_t r_sch_arb_elt_cancel(uint32_t first)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint32_t clock_half = UINT32_C(0x08000000);
    const uint32_t env = (uint32_t)(uintptr_t)sch_arb_env;
    const uint32_t pending = env + 12u;
    uint32_t current = arb_load_word(pending);
    uint32_t previous = 0;
    uint32_t result = first;

    while (current != 0u) {
        uint16_t flags = arb_load_flags(current);
        uint32_t next = arb_load_word(current);
        uint32_t retries = (flags >> 4) & 63u;

        if ((flags >> 14) != 0u && retries != 0u) {
            volatile uint8_t *priority =
                (volatile uint8_t *)(uintptr_t)(current + 22u);
            uint8_t old_priority = *priority;
            uint32_t candidate = first;
            uint32_t predecessor = 0;

            *priority = (uint8_t)(old_priority + (flags & 15u));
            *(volatile arb_halfword *)(uintptr_t)(current + 20u) =
                (uint16_t)((flags & ~UINT32_C(0x03f0)) |
                           ((retries - 1u) << 4));

            while (candidate != 0u) {
                result = ((arb_call2)r_ip_funcs_p[1696 / 4])(current,
                                                           candidate);
                if (result == 0u)
                    break;

                if (result != 5u) {
                    uint32_t duration = arb_load_word(candidate + 16u);
                    uint32_t offset = arb_load_word(candidate + 8u);
                    uint32_t start = arb_load_word(candidate + 4u);
                    uint32_t total = offset + duration;
                    uint32_t time = start + total / 625u;

                    if (arb_load_word(current + 8u) < total % 625u)
                        ++time;

                    flags = arb_load_flags(current);
                    time &= clock_mask;
                    *(volatile arb_word *)(uintptr_t)(current + 4u) = time;

                    if ((flags >> 14) > 1u) {
                        uint32_t limit = arb_load_word(current + 12u);
                        uint32_t forward = (limit - time) & clock_mask;
                        int32_t distance = forward <= clock_half
                            ? (int32_t)forward
                            : -(int32_t)((time - limit) & clock_mask);

                        if (distance <
                            (int32_t)(arb_load_word(current + 16u) / 625u))
                            goto advance;
                    }
                }

                predecessor = candidate;
                candidate = arb_load_word(candidate);
            }

            ((arb_call3)r_modules_funcs_p[32 / 4])(pending, previous, current);
            result = ((arb_call3)r_modules_funcs_p[48 / 4])(env, predecessor,
                                                           current);
            current = previous;
        }

    advance:
        previous = current;
        current = next;
    }

    if (arb_load_word(pending) != 0u)
        return ((arb_call1)r_modules_funcs_p[704 / 4])(result);

    return result;
}
