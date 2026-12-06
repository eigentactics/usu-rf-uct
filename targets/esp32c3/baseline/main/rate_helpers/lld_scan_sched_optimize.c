/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t rwip_prog_delay[];
extern uint8_t scan_anchor_point[];
extern void **r_plf_funcs_p;

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint16_t scan_halfword_t __attribute__((__may_alias__));
typedef uint32_t (*scan_platform_fn_t)(uint32_t);

uint32_t lld_scan_sched_optimize(uint32_t event_addr, uint32_t time)
{
    const uint32_t clock_mask = UINT32_C(0x0fffffff);
    const uint8_t *env =
        (const uint8_t *)(uintptr_t)*(const scan_word_t *)lld_scan_env;

    if ((env[12] & 3u) != 3u)
        return event_addr;

    uint8_t *event = (uint8_t *)(uintptr_t)event_addr;
    uint32_t delay = rwip_prog_delay[0];
    uint32_t anchor_index = (event[64] + 1u) & 1u;
    uint32_t anchor =
        (*(const scan_word_t *)(scan_anchor_point + 4u * anchor_index)
         - delay) & clock_mask;
    scan_word_t *duration = (scan_word_t *)(event + 36);

    if (time != UINT32_MAX) {
        if (((time + delay - anchor) & clock_mask) <= UINT32_C(0x07fffffe))
            *duration = 0;
        return event_addr;
    }

    uint32_t start = *(const scan_word_t *)(event + 4);
    uint32_t limit = ((anchor - start) & clock_mask) >> 1;
    if (limit >= *duration)
        return event_addr;

    *duration = limit;
    void **platform = r_plf_funcs_p;
    uint32_t index = event[56];
    scan_platform_fn_t get_base = (scan_platform_fn_t)platform[47];
    uint32_t base = get_base(UINT32_C(1024));

    *(volatile scan_halfword_t *)(uintptr_t)(base + 90u * index + 32u) =
        (uint16_t)limit;
    return base;
}
