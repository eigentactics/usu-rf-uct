/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_sync_env[];
extern uint8_t rwip_priority[];
extern uint8_t rwip_prog_delay[];
extern uint8_t co_sca2ppm[];
extern uint8_t lld_sync_max_aux_dur_tab[];
extern void *sdk_cfg_priv_opts;
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(base, off)  (*(volatile uint8_t *)((uintptr_t)(base) + (off)))
#define U16(base, off) (*(volatile alias_u16 *)((uintptr_t)(base) + (off)))
#define U32(base, off) (*(volatile alias_u32 *)((uintptr_t)(base) + (off)))

#define CLOCK_MASK UINT32_C(0x0fffffff)

typedef uint32_t (*query_fn)(void);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*end_fn)(uint32_t, uint32_t);
typedef uint32_t (*schedule_fn)(uint32_t, uint8_t *, uint32_t,
                                uint32_t, uint8_t *);

static uint32_t sign_extend_16(uint32_t value)
{
    return ((value & UINT32_C(0xffff)) ^ UINT32_C(0x8000))
           - UINT32_C(0x8000);
}

static uint32_t divu(uint32_t numerator, uint32_t denominator)
{
    return denominator ? numerator / denominator : UINT32_MAX;
}

static uint32_t read_clock(void)
{
    return ((query_fn)r_ip_funcs_p[612 / 4])();
}

uint32_t r_lld_sync_sched(uint32_t id, uint32_t retry_arg)
{
    uintptr_t env = U32(lld_sync_env, id * 4u);
    uint8_t retry = (uint8_t)retry_arg;
    uint8_t done = 0;

    for (;;) {
        uint32_t priority;
        uint32_t mode;
        uint32_t start;
        uint32_t offset;
        uint32_t window;
        uint32_t rate;

        if (retry != 0) {
            priority = U8(rwip_priority, 5);
            if (priority + U8(env, 22) > 255u)
                ((assert_fn)r_plf_funcs_p[8 / 4])(0, "lld_sync.c", 834);
            priority += U8(env, 22);
        } else {
            priority = U8(rwip_priority, 4);
        }

        mode = U8(env, 99);
        U8(env, 22) = (uint8_t)priority;

        if (mode == 1) {
            window = U32(env, 44);
            rate = U8(env, 49);
            offset = sign_extend_16(U16(env, 40));
            start = U32(env, 36);
        } else {
            uint32_t special = U8(env, 100);
            uint32_t event = U16(env, 74);
            uint32_t step = 1;
            uint32_t interval, anchor, now, delay, late, limit, reference;
            uint32_t local_ppm, remote_ppm, elapsed, drift, coarse;

            if (special != 0 && U8(env, 98) == 0) {
                uint32_t skip = U16(env, 76);
                if (skip != 0) {
                    if (retry != 0) {
                        step = UINT32_MAX;
                    } else {
                        step = sign_extend_16(skip + 1u);
                        U16(env, 78) = (uint16_t)(event + skip + 1u);
                    }
                }
            }

            interval = U32(env, 64);
            anchor = U32(env, 68);
            U16(env, 74) = (uint16_t)(event + step);
            U32(env, 68) = (anchor + step * interval) & CLOCK_MASK;

            now = read_clock();
            delay = 2u * U8(rwip_prog_delay, 0);
            anchor = U32(env, 68);
            late = (now + delay - anchor) & CLOCK_MASK;

            if (late > UINT32_C(0x08000000)) {
                (void)read_clock();
            } else {
                now = read_clock();
                delay = 2u * U8(rwip_prog_delay, 0);
                anchor = U32(env, 68);
                late = (now + delay - anchor) & CLOCK_MASK;

                if (late != 0) {
                    uint32_t last;
                    uint32_t delta;

                    event = U16(env, 74);
                    last = U16(env, 78);
                    delta = (uint16_t)(event - last);
                    interval = U32(env, 64);
                    if (delta <= UINT32_C(0x7ffe)) {
                        step = sign_extend_16(divu(interval - 1u + late,
                                                  interval));
                    } else {
                        step = sign_extend_16(last + 1u - event);
                        U8(env, 100) = 0;
                    }
                    U16(env, 74) = (uint16_t)(event + step);
                    U32(env, 68) = (anchor + step * interval) & CLOCK_MASK;
                }
            }

            if (U8(env, 87) != 0)
                limit = U32(env, 52);
            else
                limit = 6u * U32(env, 64);

            anchor = U32(env, 68);
            reference = U32(env, 60);
            if (((anchor - reference) & CLOCK_MASK) > limit)
                return ((end_fn)r_ip_funcs_p[316 / 4])(id, 8);

            local_ppm = 20;
            if (((query_fn)r_modules_funcs_p[652 / 4])() == 0)
                local_ppm = U16(p_lld_env, 212);

            remote_ppm = U8(env, 90);
            anchor = U32(env, 68);
            reference = U32(env, 56);
            remote_ppm = U16(co_sca2ppm, 2u * remote_ppm);
            elapsed = ((anchor - reference) & CLOCK_MASK) >> 4;
            drift = divu(elapsed * (remote_ppm + local_ppm), 100);

            offset = U16(env, 72);
            window = 2u * (drift + 16u);
            coarse = window / 625u;
            start = (anchor - coarse) & CLOCK_MASK;
            offset = sign_extend_16(offset - window + coarse * 625u);
            if ((offset & UINT32_C(0x80000000)) != 0) {
                offset = sign_extend_16(offset + 625u);
                start = (start - 1u) & CLOCK_MASK;
            }

            if (U8(env, 87) == 0) {
                uint32_t margin = U8(env, 86) != 0 ? 300u : 30u;
                interval = U32(env, 64);
                window += margin;
                if ((window >> 1) > ((625u * interval) >> 1) - 150u)
                    return ((end_fn)r_ip_funcs_p[316 / 4])(id, 8);
            }

            rate = U8(env, 88);
            U16(env, 82) = 0;
        }

        U32(env, 4) = start;
        uint32_t duration = 2u * window + U16(&sdk_cfg_priv_opts, 50);
        U32(env, 8) = offset;
        duration += 2u * U16(lld_sync_max_aux_dur_tab, 2u * rate);
        U32(env, 16) = duration > 400000u ? 400000u : duration;

        uint32_t result = ((schedule_fn)r_ip_funcs_p[1956 / 4])(
            id, &retry, window, rate, &done);
        if (done != 0)
            return result;
    }
}
