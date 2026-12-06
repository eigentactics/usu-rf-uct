/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_parent_monitor_assoc_time[8];
extern void **g_osi_funcs_p;
extern uint32_t wifi_mesh_event_post(uint32_t, const void *, size_t);
extern void *mesh_assoc_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mesh_assoc_word __attribute__((__may_alias__));
typedef int64_t (*mesh_assoc_clock_fn)(void);

static uint64_t mesh_assoc_read_clock(void)
{
    return (uint64_t)((mesh_assoc_clock_fn)g_osi_funcs_p[66])();
}

uint32_t mesh_post_parent_assoc_ie(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    mesh_assoc_word *stamp =
        (mesh_assoc_word *)(void *)s_parent_monitor_assoc_time;
    uint32_t lo = stamp[0];
    uint32_t hi = stamp[1];

    if ((lo | hi) == 0) {
        uint64_t initial = mesh_assoc_read_clock();
        stamp[0] = (uint32_t)initial;
        stamp[1] = (uint32_t)(initial >> 32);
    }

    uint64_t probe = mesh_assoc_read_clock();
    uint32_t probe_hi = (uint32_t)(probe >> 32);
    hi = stamp[1];
    int earlier = (int32_t)probe_hi < (int32_t)hi ||
                  (probe_hi == hi && (uint32_t)probe < stamp[0]);

    uint64_t now = mesh_assoc_read_clock();
    lo = stamp[0];
    hi = stamp[1];

    uint64_t delta;
    if (earlier) {
        /* This branch adds the saved high word and negates only the low part. */
        delta = now + (((uint64_t)hi << 32) | (uint32_t)~lo) + UINT64_C(1);
    } else {
        delta = now - (((uint64_t)hi << 32) | lo);
    }

    if ((uint32_t)(delta >> 10) <= UINT32_C(0x1d4bf))
        return (uint32_t)now;

    stamp[0] = 0;
    stamp[1] = 0;

    _Alignas(4) uint8_t event[47];
    mesh_assoc_memset(event + 4, 0, 43);
    event[0] = (uint8_t)arg0;
    event[1] = (uint8_t)(arg0 >> 8);
    event[2] = (uint8_t)arg2;
    event[3] = (uint8_t)arg1;
    return wifi_mesh_event_post(63, event, sizeof event);
}
