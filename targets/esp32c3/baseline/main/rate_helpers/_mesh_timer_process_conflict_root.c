/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t wifi_vnd_ext_mesh_roots[32];
extern uint32_t s_mesh_conflict_roots;
extern uint8_t mesh_w51_post_event_time_14[8] __attribute__((aligned(4)));
extern void **g_osi_funcs_p;

extern uint32_t _mesh_check_roots_gone(uint8_t *, uint32_t, uint32_t);

typedef uint32_t mesh_word_t __attribute__((may_alias));
typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_clock_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_quick.c";
static const char mesh_conflict_format[] =
    "E (%d) %s: [%s,%d] pandora\n\n";

static uint64_t mesh_conflict_now(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[264 / 4])();
}

uint32_t _mesh_timer_process_conflict_root(uint32_t arg)
{
    if (((wifi_vnd_ext_mesh_roots[0] | wifi_vnd_ext_mesh_roots[8]) & 1u) == 0)
        return 0;

    uint8_t *roots = (uint8_t *)(uintptr_t)s_mesh_conflict_roots;
    if (roots == 0 || roots[0] <= 9u)
        return 0;

    volatile mesh_word_t *stamp =
        (volatile mesh_word_t *)(void *)mesh_w51_post_event_time_14;

    uint64_t first = mesh_conflict_now();
    uint32_t first_hi = (uint32_t)(first >> 32);
    uint32_t saved_hi = stamp[1];
    int earlier = (int32_t)first_hi < (int32_t)saved_hi ||
                  (first_hi == saved_hi && (uint32_t)first < stamp[0]);

    uint64_t now = mesh_conflict_now();
    uint32_t saved_lo = stamp[0];
    saved_hi = stamp[1];

    uint64_t delta;
    if (earlier) {
        /* This path complements only the saved low word. */
        delta = now + (((uint64_t)saved_hi << 32) | (uint32_t)~saved_lo) + 1u;
    } else {
        delta = now - (((uint64_t)saved_hi << 32) | saved_lo);
    }

    if ((uint32_t)(delta >> 10) <= 4999u)
        return 0;

    roots = (uint8_t *)(uintptr_t)s_mesh_conflict_roots;
    for (unsigned i = 0; i < 10; ++i) {
        uint8_t *entry = roots + 24u * i;
        if (entry[9] & 1u) {
            if (_mesh_check_roots_gone(entry + 13, arg, 5) == 1u) {
                uint64_t updated = mesh_conflict_now();
                stamp[0] = (uint32_t)updated;
                stamp[1] = (uint32_t)(updated >> 32);
            }
        } else {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != 0) {
                    uint32_t time = ((mesh_log_clock_fn)osi[340 / 4])();
                    log(1, mesh_tag, mesh_conflict_format, (int32_t)time,
                        mesh_tag, mesh_file, 2381);
                }
            }
        }
    }

    return 0;
}
