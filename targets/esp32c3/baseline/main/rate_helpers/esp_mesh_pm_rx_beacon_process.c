/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t s_mesh_active_duty_cycle;
extern uint32_t s_mesh_next_awake_tbtt;
extern uint8_t s_mesh_is_awake_duty;
extern uint32_t g_mesh_dfs_compensation_ms;
_Alignas(4) extern uint8_t mesh_ps_keep_cnx[48];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_get_running_active_duty_cycle(void);
extern uint64_t hal_get_tsf_time(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void mesh_pm_tbtt_start(uint32_t);
extern uint32_t pm_is_open(void);
extern void pm_send_nullfunc(uint32_t);
extern long long __divdi3(long long, long long);

typedef uint64_t (*mesh_get_time_fn)(void);

static uint64_t mesh_pm_get_time(void)
{
    mesh_get_time_fn get_time = (mesh_get_time_fn)g_osi_funcs_p[66];
    return get_time();
}

static uint64_t mesh_pm_load_keep_time(void)
{
    uint32_t lo, hi;

    __builtin_memcpy(&lo, mesh_ps_keep_cnx, sizeof lo);
    __builtin_memcpy(&hi, mesh_ps_keep_cnx + 4, sizeof hi);
    return ((uint64_t)hi << 32) | lo;
}

static void mesh_pm_store_keep_time(uint64_t time)
{
    uint32_t lo = (uint32_t)time;
    uint32_t hi = (uint32_t)(time >> 32);

    __builtin_memcpy(mesh_ps_keep_cnx, &lo, sizeof lo);
    __builtin_memcpy(mesh_ps_keep_cnx + 4, &hi, sizeof hi);
}

uint32_t esp_mesh_pm_rx_beacon_process(uint32_t interval, uint32_t unused,
                                       uint32_t log_arg, uint32_t awake_out)
{
    (void)unused;

    uint32_t duty = esp_mesh_get_running_active_duty_cycle();
    if (s_mesh_active_duty_cycle != duty) {
        s_mesh_active_duty_cycle = duty;
        uint64_t tsf0 = hal_get_tsf_time(0);
        uint64_t tsf1 = hal_get_tsf_time(1);

        wifi_log(6, 0x1000, 3,
                 "(rx beacon)new duty:%d, tsf offset:%lldus(%d)",
                 (int32_t)duty, (long long)(tsf0 - tsf1),
                 (int32_t)log_arg);
    }

    uint32_t product = interval * s_mesh_active_duty_cycle;
    int32_t awake = (int32_t)product / 100;
    uint32_t next = interval - (uint32_t)awake
                  + 1000u * g_mesh_dfs_compensation_ms;

    s_mesh_next_awake_tbtt = (int32_t)next < 0 ? 0u : next;
    *(uint32_t *)(uintptr_t)awake_out = (uint32_t)awake;
    s_mesh_is_awake_duty = 1;
    mesh_pm_tbtt_start(interval);

    int32_t elapsed_ms = 0;
    if (mesh_pm_load_keep_time() != 0) {
        uint64_t now = mesh_pm_get_time();
        uint64_t then = mesh_pm_load_keep_time();
        elapsed_ms = (int32_t)__divdi3((long long)(now - then), 1000LL);
    }

    uint64_t keep_time = 0;
    if (pm_is_open() != 0)
        keep_time = mesh_pm_get_time();

    mesh_pm_store_keep_time(keep_time);

    if (elapsed_ms > 0x2edf)
        pm_send_nullfunc(0);

    return 0;
}
