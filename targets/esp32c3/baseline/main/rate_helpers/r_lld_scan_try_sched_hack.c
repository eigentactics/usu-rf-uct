/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t lld_scan_sync_env[];
extern uint8_t lld_scan_evt_end_reason[];
extern uint8_t sch_slice_params[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

extern uint32_t coex_schm_phase_end_ts_get(void);
extern uint32_t coex_schm_ble_scan_stop_interval_num_get(
    uint32_t interval, uint32_t window, uint32_t start, uint32_t *remainder);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(base, off)  (*(volatile uint8_t *)((uintptr_t)(base) + (off)))
#define U16(base, off) (*(volatile alias_u16 *)((uintptr_t)(base) + (off)))
#define U32(base, off) (*(volatile alias_u32 *)((uintptr_t)(base) + (off)))

typedef uint32_t (*noarg_fn)(void);
typedef void (*clear_fn)(uint32_t);
typedef uint32_t (*insert_fn)(void *);
typedef uintptr_t (*map_fn)(uint32_t);
typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);

#define IP(off, type)  ((type)((void *volatile *)r_ip_funcs_p)[(off) / 4u])
#define PLF(off, type) ((type)((void *volatile *)r_plf_funcs_p)[(off) / 4u])
#define SCAN_RAM()     (PLF(188u, map_fn)(1024u))
#define REPORT(line)   (PLF(8u, report_fn)(0u, "lld_scan.c", (line)))

__attribute__((section(".iram1.9")))
uint32_t r_lld_scan_try_sched_hack(uint32_t index, uint32_t previous_ts,
                                uint32_t retry)
{
    const uint32_t clock_mask = 0x0fffffffu;
    const uint32_t even_clock_mask = 0x0ffffffeu;
    uintptr_t env = U32(lld_scan_env, 0u);
    noarg_fn get_clock = IP(612u, noarg_fn);
    uintptr_t event = U32(env, index << 2);
    uint32_t descriptor_index = U8(event, 56u);
    uint32_t now = get_clock();
    uint32_t elapsed = (((now - previous_ts) & clock_mask) + 1u) >> 1;
    uint32_t delay = 0u;

    if (U32(lld_scan_evt_end_reason, 0u) == 1u) {
        U32(lld_scan_evt_end_reason, 0u) = 0u;
        uint32_t phase = coex_schm_phase_end_ts_get();
        if (((phase - now) & clock_mask) <= 0x08000000u) {
            phase = coex_schm_phase_end_ts_get();
            delay = ((phase - now) & clock_mask) >> 1;
        } else {
            /* This branch's signed delay is nonpositive and clamps to zero. */
            (void)coex_schm_phase_end_ts_get();
        }
    }

    uint32_t remaining = U32(event, 36u);
    if (delay + elapsed < remaining) {
        U32(event, 36u) = remaining - (delay + elapsed);
        U32(event, 4u) = (now + (delay << 1)) & even_clock_mask;
    } else {
        IP(1816u, clear_fn)(0u);
        uint32_t slice_start = U32(sch_slice_params, 0u);
        uint32_t window = U16(event, 50u);
        if (slice_start != UINT32_MAX) {
            U32(event, 4u) = slice_start;
            U32(event, 36u) = window;
        } else {
            remaining = U32(event, 36u);
            remaining = elapsed < remaining ? remaining - elapsed : 0u;
            uint32_t interval = U16(event, 48u);
            uint32_t start =
                (now + ((interval - window + remaining) << 1)) & even_clock_mask;
            U32(event, 36u) = remaining;
            U32(event, 4u) = start;

            uint32_t remainder = 0u;
            if (delay != 0u) {
                uint32_t intervals = coex_schm_ble_scan_stop_interval_num_get(
                    interval, window, start, &remainder);
                uint32_t advance = U16(event, 48u) * intervals + remainder;
                start = U32(event, 4u);
                U32(event, 4u) = (start + (advance << 1)) & even_clock_mask;
            }
            window = U16(event, 50u);
            U32(event, 36u) = window - remainder;
        }
        U32(event, 8u) = 0u;
    }

    remaining = U32(event, 36u);
    if (remaining < 2u)
        remaining = 2u;
    U32(event, 36u) = remaining;
    uint32_t slice_limit = U16(sch_slice_params, 4u);
    uint32_t duration = remaining * 1250u;
    uint32_t cutoff = U32(env, 8u);
    U32(event, 16u) = duration < slice_limit ? duration : slice_limit;

    if (cutoff <= clock_mask &&
        ((U32(event, 4u) - cutoff) & clock_mask) <= 0x07fffffeu)
        return IP(996u, noarg_fn)();

    if (retry == 0u) {
        U8(event, 22u) = U8(rwip_priority, 0u);
        U32(event, 40u) = U32(event, 4u);
    }

    uint32_t priority_flags = U8(rwip_priority, 1u);
    uint32_t phy = U8(event, 59u);
    U16(event, 20u) = 0x6000u | (priority_flags & 15u);
    if (((phy << 2) & ~12u) != 0u)
        (void)REPORT(399u);
    if ((phy & ~3u) != 0u)
        (void)REPORT(400u);

    uint32_t descriptor = descriptor_index * 90u;
    uintptr_t base = SCAN_RAM();
    U16(base, descriptor + 4u) = 0x1000u | (phy << 2) | phy;

    uint16_t window16 = U16(event, 36u);
    base = SCAN_RAM();
    U16(base, descriptor + 32u) = window16;

    uint32_t channel = U8(event, 58u);
    if ((uint8_t)(channel - 10u) <= 1u) {
        uint32_t radio = U32(0x60031048u, 0u);
        base = SCAN_RAM();
        U16(base, descriptor + 40u) = (radio & 8u) ? 0u : 0x3e72u;
    }

    remaining = U32(event, 36u);
    if (remaining > 0x3fffu)
        remaining = 0x3fffu;
    base = SCAN_RAM();
    U16(base, descriptor + 26u) = 0x8000u | remaining;

    base = SCAN_RAM();
    U16(base, descriptor + 70u) = 0u;

    if ((U8(env, 20u) & 2u) != 0u) {
        uint32_t hi = U8(env, 15u);
        uint32_t lo = U8(env, 14u);
        base = SCAN_RAM();
        U16(base, descriptor + 6u) = (hi << 8) | lo;

        hi = U8(env, 17u);
        lo = U8(env, 16u);
        base = SCAN_RAM();
        U16(base, descriptor + 8u) = (hi << 8) | lo;

        hi = U8(env, 19u);
        lo = U8(env, 18u);
        base = SCAN_RAM();
        U16(base, descriptor + 10u) = (hi << 8) | lo;
    }

    uintptr_t sync_env = U32(lld_scan_sync_env, 0u);
    uint32_t sync = sync_env != 0u && U8(sync_env, 1u) != 0u;
    U8(event, 68u) = sync;

    uint32_t flag = (U8(env, 20u) >> 1) & 1u;
    uint32_t mode = U8(env, 22u);
    uint32_t high = U8(env, 21u);
    if ((mode & ~1u) != 0u)
        (void)REPORT(750u);

    uint32_t control = (high << 8) | (mode << 6) | (sync << 3) |
                       (flag << 2) | (flag != 0u || mode != 0u);
    base = SCAN_RAM();
    U16(base, descriptor + 20u) = control;

    channel = U8(event, 58u);
    if ((channel & ~31u) != 0u)
        (void)REPORT(166u);

    base = SCAN_RAM();
    uint32_t old_control = U16(base, descriptor);
    base = SCAN_RAM();
    insert_fn insert = IP(1712u, insert_fn);
    U16(base, descriptor) = (old_control & ~31u) | channel;
    if (insert((void *)event) != 0u)
        return REPORT(1029u);

    U8(event, 67u) = 0u;
    U16(event, 54u) = 0u;
    return 0u;
}
