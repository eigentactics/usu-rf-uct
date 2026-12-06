/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t sch_slice_params[];
extern uint8_t scan_anchor_point[];
extern void **r_ip_funcs_p;

extern void lld_scan_sched_optimize(void *, uint32_t);
extern uint32_t r_lld_scan_try_sched_hack(uint32_t, uint32_t, uint32_t);

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

static inline uint32_t load_word(uintptr_t address)
{
    return *(const volatile word_alias *)address;
}

uint32_t r_lld_scan_try_sched_eco(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    const uint32_t slot_offset = index << 2;
    uintptr_t table = load_word((uintptr_t)lld_scan_env);

    if (table != 0) {
        uintptr_t scan = load_word(table + slot_offset);
        if (scan != 0) {
            uint32_t (*read_clock)(void) =
                (uint32_t (*)(void))r_ip_funcs_p[612u / 4u];
            uint32_t now = read_clock();
            lld_scan_sched_optimize((void *)scan, now);
        }
    }

    volatile half_alias *slice =
        (volatile half_alias *)(void *)(sch_slice_params + 4);
    uint16_t saved_slice = *slice;
    *slice = 2500u;

    uint32_t result = r_lld_scan_try_sched_hack(index, arg1, arg2);

    table = load_word((uintptr_t)lld_scan_env);
    *slice = saved_slice;

    if (table != 0) {
        uintptr_t scan = load_word(table + slot_offset);
        if (scan != 0) {
            uint16_t limit = *(const volatile half_alias *)(scan + 50u);
            uint32_t value = load_word(scan + 36u);
            if (value == limit) {
                uint32_t anchor = load_word(scan + 4u);
                *(volatile word_alias *)((uintptr_t)scan_anchor_point +
                                         slot_offset) = anchor;
            }
        }
    }

    return result;
}
