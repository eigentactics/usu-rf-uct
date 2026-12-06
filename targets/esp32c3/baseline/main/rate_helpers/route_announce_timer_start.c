/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **g_osi_funcs_p;
extern uint8_t ann_time_start[8];
extern uint8_t g_mesh_ann_interval[8];
extern uint8_t route_announce_timer[20];

typedef int64_t (*get_time_fn)(void);
typedef uint32_t (*timer_arm_fn)(void *, uint32_t, uint32_t);

static uint32_t load_word(const uint8_t *p)
{
    uint32_t word;
    memcpy(&word, p, sizeof word);
    return word;
}

uint32_t route_announce_timer_start(void)
{
    uint64_t now = (uint64_t)((get_time_fn)g_osi_funcs_p[264 / 4])();
    uint32_t now_hi = (uint32_t)(now >> 32);
    uint32_t start_hi = load_word(ann_time_start + 4);
    const uint32_t sign_bit = UINT32_C(0x80000000);
    int earlier = (now_hi ^ sign_bit) < (start_hi ^ sign_bit) ||
                  (now_hi == start_hi &&
                   (uint32_t)now < load_word(ann_time_start));

    now = (uint64_t)((get_time_fn)g_osi_funcs_p[264 / 4])();
    uint32_t start_lo = load_word(ann_time_start);
    start_hi = load_word(ann_time_start + 4);

    uint32_t now_lo = (uint32_t)now;
    uint32_t delta_lo = now_lo - start_lo;
    uint32_t delta_hi = (uint32_t)(now >> 32);

    /* The earlier-time branch is now + hi:~lo + 1 in retail: it adds the high
     * words plus the carry of ~lo + 1 (2^32 - lo) rather than subtracting. */
    if (earlier)
        delta_hi += start_hi + 1u;
    else
        delta_hi -= start_hi;
    delta_hi -= (uint32_t)(now_lo < start_lo);

    uint64_t delta = ((uint64_t)delta_hi << 32) | delta_lo;
    unsigned offset = !(delta_hi & sign_bit) &&
                      (delta >> 10) > UINT64_C(5000) ? 4u : 0u;

    void **osi = g_osi_funcs_p;
    uint32_t interval = load_word(g_mesh_ann_interval + offset);
    return ((timer_arm_fn)osi[224 / 4])(route_announce_timer, interval, 0);
}
