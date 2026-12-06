/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t *volatile lld_sync_env[];
extern uint8_t *volatile p_lld_env;
extern const volatile uint8_t rwip_priority[];
extern const volatile uint8_t rwip_prog_delay;
extern const volatile uint8_t sdk_cfg_priv_opts[];
extern const volatile uint16_t co_sca2ppm[];
extern const volatile uint16_t lld_sync_max_aux_dur_tab[];

/*
 * The listing does not contain the bytes of the assertion string.
 * If .LC0 is local in lld_sync.o, expose that exact string as .LC0
 * when linking this replacement.
 */
extern const char sync_sched_assert_site[] __asm__("w59_lld_sync_LC0");

extern void r_assert_err(const char *, const char *, uint32_t);
extern uint32_t r_lld_read_clock(void);
extern uint32_t r_rwip_active_check(void);
extern uint32_t r_lld_sync_insert_eco(uint32_t, uint8_t *, uint32_t,
                                     uint32_t, uint8_t *);
extern void r_ble_log_internal_x4(uint32_t, uint32_t, uint32_t, uint32_t,
                                  uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_lld_sync_cleanup(uint32_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(const volatile uint8_t *p, size_t off)
{
    return p[off];
}

static inline uint16_t load16(const volatile uint8_t *p, size_t off)
{
    return *(const volatile alias_u16 *)(p + off);
}

static inline uint32_t load32(const volatile uint8_t *p, size_t off)
{
    return *(const volatile alias_u32 *)(p + off);
}

static inline void store8(volatile uint8_t *p, size_t off, uint8_t value)
{
    p[off] = value;
}

static inline void store16(volatile uint8_t *p, size_t off, uint16_t value)
{
    *(volatile alias_u16 *)(p + off) = value;
}

static inline void store32(volatile uint8_t *p, size_t off, uint32_t value)
{
    *(volatile alias_u32 *)(p + off) = value;
}

static inline uint32_t sext16(uint32_t value)
{
    return ((value & UINT32_C(0xffff)) ^ UINT32_C(0x8000))
           - UINT32_C(0x8000);
}

uint32_t r_lld_sync_sched(uint32_t id, uint8_t retry)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    volatile uint8_t *const env = lld_sync_env[id];
    uint8_t done = 0;

    for (;;) {
        uint8_t retry_now = retry;
        uint8_t priority;
        uint8_t mode;
        uint32_t coarse, fine, window, phy;

        if (retry_now == 0) {
            priority = rwip_priority[4];
        } else {
            uint32_t increment = rwip_priority[5];
            if (increment + load8(env, 22) > 255u)
                r_assert_err(NULL, sync_sched_assert_site, 834);
            priority = (uint8_t)(increment + load8(env, 22));
        }

        mode = load8(env, 99);
        store8(env, 22, priority);

        if (mode == 1) {
            window = load32(env, 44);
            phy = load8(env, 49);
            fine = sext16(load16(env, 40));
            coarse = load32(env, 36);
        } else {
            uint8_t skip_enabled = load8(env, 100);
            uint32_t counter = load16(env, 74);
            uint32_t step = 1;

            if (skip_enabled != 0 && load8(env, 98) == 0) {
                uint32_t skip = load16(env, 76);
                if (skip != 0) {
                    step = UINT32_MAX;
                    if (retry_now == 0) {
                        step = sext16(skip + 1u);
                        store16(env, 78, (uint16_t)(counter + skip + 1u));
                    }
                }
            }

            uint32_t interval = load32(env, 64);
            uint32_t anchor = load32(env, 68);
            store16(env, 74, (uint16_t)(counter + step));
            store32(env, 68, (anchor + step * interval) & clock_mask);

            uint32_t now = r_lld_read_clock();
            uint32_t delay = (uint32_t)rwip_prog_delay * 2u;
            anchor = load32(env, 68);
            uint32_t late = (now + delay - anchor) & clock_mask;

            now = r_lld_read_clock();
            if (late <= UINT32_C(0x08000000)) {
                delay = (uint32_t)rwip_prog_delay * 2u;
                anchor = load32(env, 68);
                late = (now + delay - anchor) & clock_mask;
                if (late != 0) {
                    counter = load16(env, 74);
                    uint32_t limit = load16(env, 78);
                    interval = load32(env, 64);

                    if ((uint16_t)(counter - limit) > 0x7ffeu) {
                        step = sext16(limit + 1u - counter);
                        store8(env, 100, 0);
                    } else {
                        uint32_t numerator = interval - 1u + late;
                        /* RV32 DIVU returns all ones for a zero divisor. */
                        step = sext16(interval != 0
                                      ? numerator / interval : UINT32_MAX);
                    }

                    store16(env, 74, (uint16_t)(counter + step));
                    store32(env, 68, (anchor + step * interval) & clock_mask);
                }
            }

            uint32_t established = load8(env, 87);
            uint32_t timeout;
            if (established != 0)
                timeout = load32(env, 52);
            else
                timeout = 6u * load32(env, 64);

            anchor = load32(env, 68);
            uint32_t reference = load32(env, 60);
            if (timeout < ((anchor - reference) & clock_mask)) {
                uint32_t event = load16(env, 74);
                event |= (id << 16) | (established << 24);
                interval = load32(env, 64);
                r_ble_log_internal_x4(UINT32_C(0x6005015d), interval,
                                      timeout, anchor, event);
                return r_lld_sync_cleanup(id, 8);
            }

            uint32_t local_ppm = 20;
            if (r_rwip_active_check() == 0)
                local_ppm = load16(p_lld_env, 212);

            uint32_t sca = load8(env, 90);
            anchor = load32(env, 68);
            reference = load32(env, 56);
            uint32_t ppm = (uint32_t)co_sca2ppm[sca] + local_ppm;
            uint32_t elapsed = ((anchor - reference) & clock_mask) >> 4;
            uint32_t drift = (elapsed * ppm) / 100u;
            uint32_t anchor_fine = load16(env, 72);

            window = (drift + 16u) * 2u;
            uint32_t whole = window / 625u;
            coarse = (anchor - whole) & clock_mask;
            fine = sext16(anchor_fine - window + whole * 625u);
            if ((fine & UINT32_C(0x80000000)) != 0) {
                coarse = (coarse - 1u) & clock_mask;
                fine = sext16(fine + 625u);
            }

            if (load8(env, 87) == 0) {
                uint32_t extra = load8(env, 86) != 0 ? 300u : 30u;
                interval = load32(env, 64);
                window += extra;
                if ((window >> 1) > (((interval * 625u) >> 1) - 150u)) {
                    uint32_t event = (uint32_t)load16(env, 74) | (id << 16);
                    r_ble_log_internal_x3(UINT32_C(0x4005015e), window,
                                          interval, event);
                    return r_lld_sync_cleanup(id, 8);
                }
            }

            phy = load8(env, 88);
            store16(env, 82, 0);
        }

        store32(env, 4, coarse);
        uint32_t guard = load16(sdk_cfg_priv_opts, 50);
        store32(env, 8, fine);
        uint32_t duration = window * 2u + guard;
        duration += (uint32_t)lld_sync_max_aux_dur_tab[phy] * 2u;
        if (duration > 400000u)
            duration = 400000u;
        store32(env, 16, duration);

        uint32_t result = r_lld_sync_insert_eco(id, &retry, window, phy, &done);
        if (done != 0)
            return result;
    }
}
