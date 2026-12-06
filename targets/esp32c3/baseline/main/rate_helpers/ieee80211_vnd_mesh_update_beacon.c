/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern const uint8_t *g_osi_funcs_p;
extern void *g_wifi_global_lock;

typedef void (*lock_fn)(void *);

void ieee80211_vnd_mesh_update_beacon(int take_lock)
{
    lock_fn fn;

    if (take_lock != 0) {
        memcpy(&fn, g_osi_funcs_p + 84, sizeof fn);
        fn(g_wifi_global_lock);
    }

    g_ic[0x214] = 1;

    if (take_lock != 0) {
        memcpy(&fn, g_osi_funcs_p + 88, sizeof fn);
        fn(g_wifi_global_lock);
    }
}
