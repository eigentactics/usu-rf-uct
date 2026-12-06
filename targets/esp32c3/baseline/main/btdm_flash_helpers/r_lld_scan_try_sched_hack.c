/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * lld_scan.o's .LANCHOR2 is the member-local word lld_scan_evt_end_reason
 * and .LC0 is "lld_scan.c"; the member rewrite exports both.
 */
extern volatile uint32_t lld_scan_sched_hack_anchor2 __asm__("w59_lld_scan_LANCHOR2");
extern const char lld_scan_sched_hack_lc0[] __asm__("w59_lld_scan_LC0");

extern volatile uint32_t lld_scan_env;
extern volatile uint32_t lld_scan_sync_env;
extern volatile unsigned char sch_slice_params[];
extern volatile unsigned char rwip_priority[];

/*
 * These declarations describe the RV32 register interface. The uint32_t
 * returns on the tail paths preserve the outgoing a0 register, even for
 * firmware interfaces that expose no C return value.
 */
extern uint32_t r_lld_read_clock(void);
extern uint32_t coex_schm_phase_end_ts_get(void);
extern uint32_t r_sch_slice_bg_remove(uint32_t);
extern uint32_t coex_schm_ble_scan_stop_interval_num_get(
    uint32_t, uint32_t, uint32_t, uint32_t *);
extern uint32_t r_lld_scan_end(uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern uint32_t r_sch_arb_insert(uintptr_t);
extern uint32_t r_assert_err(uint32_t, const char *, uint32_t);
extern uint32_t r_ble_log_internal_x3(
    uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t r_ble_log_internal_x4(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

typedef uint16_t scan_u16_alias __attribute__((__may_alias__));
typedef uint32_t scan_u32_alias __attribute__((__may_alias__));

static inline uint32_t read8(uintptr_t base, uint32_t offset)
{
    return *(volatile unsigned char *)(base + offset);
}

static inline uint32_t read16(uintptr_t base, uint32_t offset)
{
    return *(volatile scan_u16_alias *)(base + offset);
}

static inline uint32_t read32(uintptr_t base, uint32_t offset)
{
    return *(volatile scan_u32_alias *)(base + offset);
}

static inline void write8(uintptr_t base, uint32_t offset, uint32_t value)
{
    *(volatile unsigned char *)(base + offset) = (unsigned char)value;
}

static inline void write16(uintptr_t base, uint32_t offset, uint32_t value)
{
    *(volatile scan_u16_alias *)(base + offset) = (uint16_t)value;
}

static inline void write32(uintptr_t base, uint32_t offset, uint32_t value)
{
    *(volatile scan_u32_alias *)(base + offset) = value;
}

/* Every exchange-memory access obtains its base separately. */
static inline void exchange_write16(uint32_t offset, uint32_t value)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    write16(base, offset, value);
}

uint32_t r_lld_scan_try_sched_hack(uint32_t index, uint32_t previous_clock,
                                 uint32_t keep_priority)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint32_t even_clock_mask = UINT32_C(0x0ffffffe);
    const uintptr_t slice = (uintptr_t)sch_slice_params;
    const uintptr_t env = lld_scan_env;
    const uintptr_t scan = read32(env, index << 2);
    const uint32_t slot = read8(scan, 56u) * 90u;

    const uint32_t now = r_lld_read_clock();
    uint32_t live_a0 = now;
    const uint32_t elapsed = (((now - previous_clock) & clock_mask) + 1u) >> 1;
    uint32_t phase_delay = 0;

    if (lld_scan_sched_hack_anchor2 == 1u) {
        lld_scan_sched_hack_anchor2 = 0;
        const uint32_t first_end = coex_schm_phase_end_ts_get();
        const uint32_t forward = (first_end - now) & clock_mask;

        live_a0 = coex_schm_phase_end_ts_get();
        if (forward <= UINT32_C(0x08000000)) {
            phase_delay = ((live_a0 - now) & clock_mask) >> 1;
        }
        /* The other arm divides a nonpositive distance and clamps to zero. */
    }

    const uint32_t consumed = elapsed + phase_delay;
    uint32_t window = read32(scan, 36u);
    if (consumed < window) {
        write32(scan, 36u, window - consumed);
        write32(scan, 4u, (now + (phase_delay << 1)) & even_clock_mask);
    } else {
        live_a0 = r_sch_slice_bg_remove(0u);
        const uint32_t forced_start = read32(slice, 0u);
        const uint32_t configured_window = read16(scan, 50u);

        if (forced_start != UINT32_MAX) {
            write32(scan, 4u, forced_start);
            write32(scan, 36u, configured_window);
        } else {
            window = read32(scan, 36u);
            const uint32_t remaining = elapsed < window ? window - elapsed : 0u;
            const uint32_t interval = read16(scan, 48u);
            const uint32_t start =
                (now + ((interval - configured_window + remaining) << 1))
                & even_clock_mask;
            uint32_t remainder = 0;

            write32(scan, 36u, remaining);
            write32(scan, 4u, start);
            if (phase_delay != 0u) {
                live_a0 = coex_schm_ble_scan_stop_interval_num_get(
                    interval, configured_window, start, &remainder);
                const uint32_t updated_interval = read16(scan, 48u);
                const uint32_t delta = updated_interval * live_a0 + remainder;
                const uint32_t updated_start = read32(scan, 4u);
                write32(scan, 4u,
                        (updated_start + (delta << 1)) & even_clock_mask);
            }
            write32(scan, 36u, read16(scan, 50u) - remainder);
        }
        write32(scan, 8u, 0u);
    }

    window = read32(scan, 36u);
    if (window < 2u)
        window = 2u;
    write32(scan, 36u, window);

    const uint32_t duration_limit = read16(slice, 4u);
    const uint32_t duration = window * 1250u;
    const uint32_t end_clock = read32(env, 8u);
    write32(scan, 16u, duration < duration_limit ? duration : duration_limit);

    if (end_clock <= clock_mask &&
        ((read32(scan, 4u) - end_clock) & clock_mask) <= UINT32_C(0x07fffffe))
        return r_lld_scan_end(live_a0);

    const uintptr_t priority = (uintptr_t)rwip_priority;
    if (keep_priority == 0u) {
        write8(scan, 22u, read8(priority, 0u));
        write32(scan, 40u, read32(scan, 4u));
    }

    const uint32_t priority_flags = read8(priority, 1u);
    const uint32_t mode = read8(scan, 59u);
    const uint32_t shifted_mode = mode << 2;
    write16(scan, 20u, UINT32_C(0x6000) | (priority_flags & 15u));

    if ((shifted_mode & ~UINT32_C(12)) != 0u)
        r_assert_err(0u, lld_scan_sched_hack_lc0, 399u);
    if ((mode & ~UINT32_C(3)) != 0u)
        r_assert_err(0u, lld_scan_sched_hack_lc0, 400u);

    exchange_write16(slot + 4u, UINT32_C(0x1000) | shifted_mode | mode);
    exchange_write16(slot + 32u, read16(scan, 36u));

    const uint32_t initial_channel = read8(scan, 58u);
    if (initial_channel == 10u || initial_channel == 11u) {
        const uint32_t reg = read32((uintptr_t)UINT32_C(0x60031048), 0u);
        exchange_write16(slot + 40u, (reg & 8u) != 0u ? 0u : 0x3e72u);
    }

    window = read32(scan, 36u);
    if (window > 0x3fffu)
        window = 0x3fffu;
    exchange_write16(slot + 26u, 0x8000u | window);
    exchange_write16(slot + 70u, 0u);

    if ((read8(env, 20u) & 2u) != 0u) {
        for (uint32_t i = 0; i < 6u; i += 2u) {
            const uint32_t hi = read8(env, 15u + i);
            const uint32_t lo = read8(env, 14u + i);
            exchange_write16(slot + 6u + i, (hi << 8) | lo);
        }
    }

    const uintptr_t sync = lld_scan_sync_env;
    const uint32_t sync_active = sync != 0u && read8(sync, 1u) != 0u;
    write8(scan, 68u, sync_active);

    const uint32_t address_flag = (read8(env, 20u) >> 1) & 1u;
    const uint32_t filter = read8(env, 22u);
    const uint32_t filter_id = read8(env, 21u);
    const uint32_t filter_enabled = filter != 0u || address_flag != 0u;
    const uint32_t shifted_filter = filter << 6;
    if ((shifted_filter & ~UINT32_C(64)) != 0u)
        r_assert_err(0u, lld_scan_sched_hack_lc0, 750u);

    exchange_write16(slot + 20u, (address_flag << 2) | (filter_id << 8) |
                     shifted_filter | (sync_active << 3) | filter_enabled);

    const uint32_t channel = read8(scan, 58u);
    if ((channel & ~UINT32_C(31)) != 0u)
        r_assert_err(0u, lld_scan_sched_hack_lc0, 166u);

    const uintptr_t exchange_base = r_emi_get_mem_addr_by_offset(1024u);
    const uint32_t old_channel_word = read16(exchange_base, slot);
    exchange_write16(slot, (old_channel_word & ~UINT32_C(31)) | channel);

    const uint32_t status = r_sch_arb_insert(scan);
    const uint32_t scheduled_clock = read32(scan, 4u);
    const uint32_t event_priority = read8(scan, 22u);
    const uint32_t scheduled_duration = read32(scan, 16u);
    const uint32_t fine_offset = read32(scan, 8u);
    const uint32_t log_time =
        (uint32_t)(((uint64_t)scheduled_clock * 625u + fine_offset) >> 1);
    const uint32_t log_index = (event_priority << 8) | index;

    if (status == 0u) {
        write8(scan, 67u, 0u);
        write16(scan, 54u, 0u);
        const uint32_t scheduled_window = read32(scan, 36u);
        return r_ble_log_internal_x4(UINT32_C(0x40410141), log_time,
                                    scheduled_duration, scheduled_window,
                                    log_index);
    }

    r_ble_log_internal_x3(UINT32_C(0x80410142), log_time,
                          scheduled_duration, log_index);
    return r_assert_err(0u, lld_scan_sched_hack_lc0, 1029u);
}
