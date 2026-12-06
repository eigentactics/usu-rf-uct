/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint16_t s_mesh_monitor_parent_cfg;
extern uint8_t s_parent_monitor_weak_time[8];
extern uint8_t s_parent_worse_rssi_time[8];
extern uint8_t s_parent_monitor_assoc_time[8];
extern void **g_osi_funcs_p;

typedef int64_t (*mesh_time_fn)(void);
typedef uint32_t mesh_alias_word __attribute__((__may_alias__));

static void mesh_store_monitor_time(uint8_t *dst)
{
    uint64_t time = (uint64_t)((mesh_time_fn)g_osi_funcs_p[66])();
    volatile mesh_alias_word *words = (volatile mesh_alias_word *)dst;

    words[0] = (uint32_t)time;
    words[1] = (uint32_t)(time >> 32);
}

uint32_t mesh_set_parent_monitor_config(void *config)
{
    if (config == 0)
        return 258;

    const volatile unsigned char *src = config;
    volatile unsigned char *dst =
        (volatile unsigned char *)&s_mesh_monitor_parent_cfg;

    dst[0] = src[0];
    unsigned char second = src[1];
    dst[1] = second;

    if (second != 0) {
        mesh_store_monitor_time(s_parent_monitor_weak_time);
        mesh_store_monitor_time(s_parent_worse_rssi_time);
    }

    if (dst[0] != 0)
        mesh_store_monitor_time(s_parent_monitor_assoc_time);

    return 0;
}
