/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern uint8_t rwip_priority[];
extern void *sdk_cfg_priv_opts;
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define BYTE(base, off) (*(volatile uint8_t *)((base) + (off)))
#define HALF(base, off) (*(volatile alias_u16 *)((base) + (off)))
#define WORD(base, off) (*(volatile alias_u32 *)((base) + (off)))
#define CLOCK_MASK UINT32_C(0x0fffffff)

static uint16_t update_distance(uintptr_t env)
{
    uint32_t skipped = HALF(env, 126);
    uint32_t counter = HALF(env, 124);
    return (uint16_t)(counter + skipped - HALF(env, 68));
}

static uint32_t update_reference(uintptr_t env, uint32_t anchor)
{
    uint16_t count = update_distance(env);
    while (count != 0) {
        anchor = (anchor - WORD(env, 100)) & CLOCK_MASK;
        --count;
    }
    return anchor;
}

static uint32_t apply_timing(uintptr_t env, uint32_t anchor, uint32_t centered)
{
    anchor = (anchor + HALF(env, 60)) & CLOCK_MASK;
    if (centered)
        anchor = (anchor + (HALF(env, 64) >> 1)) & CLOCK_MASK;

    WORD(env, 100) = WORD(env, 52);
    HALF(env, 114) = HALF(env, 62);
    WORD(env, 104) = WORD(env, 56);
    return anchor;
}

uint32_t r_lld_con_sched_hack(uint32_t link, uint32_t deadline,
                              uint32_t adjust)
{
    uintptr_t env = WORD((uintptr_t)lld_con_env, link << 2);
    uintptr_t options = (uintptr_t)&sdk_cfg_priv_opts;
    uint32_t window = (uint32_t)BYTE(options, 26) << 1;
    uint32_t flags = HALF(env, 132);
    uint32_t anchor = WORD(env, 72);
    uint32_t fine = 0;

    if ((flags & 2u) == 0)
        BYTE(env, 22) = 31;

    uint32_t pending = BYTE(env, 70);
    if ((flags & 3u) == 3u) {
        BYTE(env, 150) = 0;
        if (adjust && (flags & 0x4000u)) {
            uint32_t latency = HALF(env, 114);
            if (latency && (flags & 0x404u) == 0x400u &&
                (flags & 8u) == 0 && pending == 0) {
                anchor = (anchor + latency * WORD(env, 100)) & CLOCK_MASK;
                HALF(env, 126) = (uint16_t)(HALF(env, 126) + latency);
                BYTE(env, 150) = 1;
            }
        }
    }

    while (((deadline - anchor) & CLOCK_MASK) <= 0x07fffffeu) {
        anchor = (anchor + WORD(env, 100)) & CLOCK_MASK;
        HALF(env, 126) = (uint16_t)(HALF(env, 126) + 1u);
    }

    uint32_t reference = WORD(env, 88);
    if (pending == 1 && BYTE(env, 67) == 0 &&
        update_distance(env) <= 0x7ffeu) {
        if (BYTE(env, 66) == 0) {
            uint32_t centered = flags & 1u;
            anchor = apply_timing(env, anchor, centered);
            BYTE(env, 66) = 1;
            if (centered) {
                ((void (*)(uint32_t))r_ip_funcs_p[876 / 4])(BYTE(env, 142));
                centered = HALF(env, 132) & 1u;
            }
            if (!centered)
                BYTE(env, 67) = 1;
        }
        reference = update_reference(env, anchor);
    }

    uint32_t limit;
    if (HALF(env, 132) & 2u)
        limit = WORD(env, 104);
    else
        limit = 6u * WORD(env, 100);

    for (;;) {
        uint32_t elapsed = (anchor - reference) & CLOCK_MASK;
        flags = HALF(env, 132);
        if (elapsed > limit) {
            return ((uint32_t (*)(uint32_t, uint32_t, uint32_t))
                    r_ip_funcs_p[800 / 4])(link, 1, (flags & 2u) ? 8 : 62);
        }

        uint32_t start = anchor;
        if (flags & 1u) {
            uint32_t delta = (anchor - WORD(env, 80)) & CLOCK_MASK;
            fine = HALF(env, 110);
            if (fine & 0x8000u)
                fine |= 0xffff0000u;

            uint32_t local_ppm = 20;
            if (((uint32_t (*)(void))r_modules_funcs_p[652 / 4])() == 0)
                local_ppm = HALF((uintptr_t)p_lld_env, 212);

            window = ((uint32_t)HALF(env, 122) + local_ppm) * delta / 1600u;
            uintptr_t state = ((uintptr_t (*)(void))r_ip_funcs_p[2332 / 4])();
            window = (window + 64u) << 1;

            uintptr_t count_addr = state + (link << 1) + 40u;
            if (adjust)
                HALF(count_addr, 0) = 0;

            if ((HALF(env, 132) & 2u) == 0) {
                window += (uint32_t)HALF(env, 112) * 625u;
            } else {
                uint32_t counter = HALF(env, 124);
                if (counter <= 6u &&
                    (!adjust || (counter == 0 && HALF(env, 152) == 0xffffu))) {
                    uint32_t base = (uint32_t)HALF(env, 112) * 625u;
                    uint32_t count = HALF(count_addr, 0);
                    uint32_t product = count * base;
                    uint32_t half_product = (product >> 1) |
                                            (product & UINT32_C(0x80000000));
                    window += base + half_product;
                    uint32_t cap = WORD(env, 100) * 625u;
                    if (window > cap)
                        window = cap;
                    HALF(count_addr, 0) = (uint16_t)(count + 1u);
                }
            }

            if (BYTE(env, 70) == 1 && BYTE(env, 66) != 0 &&
                BYTE(env, 67) == 0)
                window += (uint32_t)HALF(env, 64) * 625u;

            uint32_t half_window = window >> 1;
            uint32_t ticks = half_window / 625u;
            start = (anchor - ticks) & CLOCK_MASK;
            fine = fine - half_window + ticks * 625u;
            if (fine & UINT32_C(0x80000000)) {
                start = (start - 1u) & CLOCK_MASK;
                fine += 625u;
            }

            uint32_t duration = WORD(env, 92);
            WORD(env, 8) = fine;
            WORD(env, 16) = duration + window;
        }

        WORD(env, 4) = start;
        uint32_t result = ((uint32_t (*)(void *))r_ip_funcs_p[1712 / 4])(
            (void *)env);
        if (result == 0) {
            flags = HALF(env, 132);
            BYTE(env, 143) = 0;
            WORD(env, 72) = anchor;
            if (flags & 1u) {
                HALF(env, 108) = (uint16_t)fine;
                WORD(env, 76) = window + ((uint32_t)BYTE(options, 26) << 1);
            }
            return 0;
        }

        uint32_t priority = BYTE(env, 22);
        uint32_t increment = BYTE((uintptr_t)rwip_priority, 9);
        pending = BYTE(env, 70);
        BYTE(env, 22) = (uint8_t)(priority + increment);
        anchor = (anchor + WORD(env, 100)) & CLOCK_MASK;
        uint16_t skipped = (uint16_t)(HALF(env, 126) + 1u);
        HALF(env, 126) = skipped;

        if (pending != 1 || BYTE(env, 67) != 0)
            continue;
        uint32_t instant = HALF(env, 68);
        if ((uint16_t)(skipped - instant + HALF(env, 124)) > 0x7ffeu)
            continue;

        if (BYTE(env, 66) == 0) {
            uint32_t centered = HALF(env, 132) & 1u;
            anchor = apply_timing(env, anchor, centered);
            if (centered)
                ((void (*)(uint32_t))r_ip_funcs_p[876 / 4])(BYTE(env, 142));

            flags = HALF(env, 132);
            BYTE(env, 66) = 1;
            limit = WORD(env, 104);
            if ((flags & 1u) == 0)
                BYTE(env, 67) = 1;
        }
        reference = update_reference(env, anchor);
    }
}
