/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **g_osi_funcs_p;
extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint8_t s_mesh_rssi_threshold[12];
extern uint8_t s_parent_monitor_weak_time[8];
extern uint8_t s_parent_worse_rssi_time[8];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint32_t wifi_mesh_event_post(int32_t, void *, size_t);
extern void *event_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef int64_t (*mesh_clock_fn)(void);

static inline uint32_t load_word(const uint8_t *p)
{
    return *(const volatile mesh_word *)p;
}

static inline uint64_t load_time(const uint8_t *p)
{
    uint32_t lo = load_word(p);
    uint32_t hi = load_word(p + 4);
    return ((uint64_t)hi << 32) | lo;
}

static inline void store_time(uint8_t *p, uint64_t t)
{
    *(volatile mesh_word *)p = (uint32_t)t;
    *(volatile mesh_word *)(p + 4) = (uint32_t)(t >> 32);
}

static inline mesh_clock_fn mesh_clock(void)
{
    return (mesh_clock_fn)g_osi_funcs_p[66];
}

uint32_t mesh_post_parent_weak_rssi(uint32_t, uint32_t, uint32_t);

/* The machine entry also reads the incoming a3 register on the weak path. */
uint32_t mesh_post_parent_weak_rssi_entry(uint32_t, uint32_t, uint32_t,
                                         uint32_t)
    __asm__("mesh_post_parent_weak_rssi");

uint32_t mesh_post_parent_weak_rssi_entry(uint32_t first, uint32_t second,
                                         uint32_t rssi, uint32_t flags)
{
    mesh_clock_fn initial_clock = mesh_clock();
    uint64_t now;

    if ((int32_t)rssi >= (int32_t)load_word(g_mesh_cfg_switch_parent + 4)) {
        now = (uint64_t)initial_clock();
        store_time(s_parent_monitor_weak_time, now);
        now = (uint64_t)mesh_clock()();
        store_time(s_parent_worse_rssi_time, now);
        return (uint32_t)now;
    }

    if (load_time(s_parent_monitor_weak_time) == 0)
        store_time(s_parent_monitor_weak_time, (uint64_t)initial_clock());

    if (load_time(s_parent_worse_rssi_time) == 0)
        store_time(s_parent_worse_rssi_time, (uint64_t)mesh_clock()());

    now = (uint64_t)mesh_clock()();
    uint32_t weak_hi = load_word(s_parent_monitor_weak_time + 4);
    uint32_t now_hi = (uint32_t)(now >> 32);
    int clock_went_back =
        (int32_t)now_hi < (int32_t)weak_hi ||
        (now_hi == weak_hi &&
         (uint32_t)now < load_word(s_parent_monitor_weak_time));

    now = (uint64_t)mesh_clock()();
    uint64_t weak_start = load_time(s_parent_monitor_weak_time);
    uint64_t delta;
    /* a0 when the function returns without posting: retail leaves the last value
     * of its elapsed-time arithmetic there (the second clock reading, or the
     * low-word compare of the subtraction). */
    uint32_t leftover;
    if (clock_went_back) {
        /* Retail complements only the low word: now + hi:~lo + 1. */
        delta = now + ((weak_start & UINT64_C(0xffffffff00000000)) |
                       (uint32_t)~(uint32_t)weak_start) + 1u;
        leftover = (uint32_t)now;
    } else {
        delta = now - weak_start;
        leftover = (uint32_t)now < (uint32_t)now - (uint32_t)weak_start;
    }
    uint32_t duration = (uint32_t)(delta >> 10);
    int32_t low_rssi = (int32_t)load_word(s_mesh_rssi_threshold + 8);
    uint8_t logged = 0;

    if (low_rssi < (int32_t)rssi) {
        now = (uint64_t)mesh_clock()();
        store_time(s_parent_worse_rssi_time, now);
    } else {
        uint32_t limit = load_word(g_mesh_cfg_switch_parent);
        if (duration >= limit && (flags & 2u) == 0) {
            wifi_log(1, 32, 3,
                     "%d<duration>%dsecs(%dsecs) beacon from worse parent, "
                     "rssi:%d(low threshold:%d)\n",
                     0x14ab, (int)(duration >> 10),
                     (int)((int32_t)limit >> 10), (int32_t)rssi, low_rssi);
            store_time(s_parent_worse_rssi_time, 0);
            logged = 1;
        }
    }

    uint32_t limit = load_word(g_mesh_cfg_switch_parent);
    if ((duration < limit || (flags & 2u) != 0) && !logged)
        return low_rssi < (int32_t)rssi ? (uint32_t)now : leftover;

    _Alignas(4) uint8_t event[47];
    store_time(s_parent_worse_rssi_time, 0);
    store_time(s_parent_monitor_weak_time, 0);
    event_memset(event + 4, 0, 43);
    event[0] = (uint8_t)first;
    event[1] = (uint8_t)(first >> 8);
    event[2] = (uint8_t)rssi;
    event[3] = (uint8_t)second;
    event[4] = logged;
    return wifi_mesh_event_post(61, event, sizeof event);
}
