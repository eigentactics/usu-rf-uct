/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_mesh_is_awake_duty;
extern uint32_t s_mesh_next_awake_tbtt;
extern uint32_t s_mesh_active_duty_cycle;
extern uint32_t g_mesh_dfs_compensation_ms;
extern uint8_t mesh_ps_keep_cnx[48];
extern void **g_osi_funcs_p;

extern uint32_t ppCheckTxQIdle(uint32_t);
extern int pm_is_waked(void);
extern int pm_is_dream(void);
extern int pm_is_sleeping(void);
extern void pm_go_to_sleep(void);
extern void pm_go_to_wake(uint32_t, uint32_t);
extern uint32_t esp_mesh_get_running_active_duty_cycle(void);
extern uint64_t hal_get_tsf_time(uint32_t);
extern void ieee80211_hostap_send_beacon_process(uint32_t);
extern void mesh_pm_tbtt_start(uint32_t);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int64_t __divdi3(int64_t, int64_t);

/* The target uses aligned word accesses into this byte-declared object. */
typedef uint32_t mesh_word __attribute__((__may_alias__));
typedef uint64_t (*mesh_clock_fn)(void);

static uint32_t load_word(const void *p)
{
    return *(const volatile mesh_word *)p;
}

static void store_word(void *p, uint32_t value)
{
    *(volatile mesh_word *)p = value;
}

static uint64_t mesh_clock(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[264 / sizeof(void *)])();
}

static int32_t rv32_signed_div(int32_t dividend, int32_t divisor)
{
    if (divisor == 0)
        return -1;
    if (dividend == INT32_MIN && divisor == -1)
        return INT32_MIN;
    return dividend / divisor;
}

uint32_t esp_mesh_pm_tbtt_timeout_process(uint32_t interval,
                                         uint32_t unused,
                                         void *timeout)
{
    (void)unused;

    if (s_mesh_is_awake_duty != 0) {
        uint32_t next = s_mesh_next_awake_tbtt;
        s_mesh_is_awake_duty = 0;
        store_word(timeout, next);

        if (ppCheckTxQIdle(1) == 0) {
            pm_go_to_sleep();
        } else {
            int waked = pm_is_waked();
            int dream = pm_is_dream();
            int sleeping = pm_is_sleeping();
            wifi_log(1, 0x1000, 2,
                     "(->sleep)busy, waked:%d, dream:%d, sleep:%d",
                     waked, dream, sleeping);
        }
        return 0;
    }

    uint32_t duty = esp_mesh_get_running_active_duty_cycle();
    if (duty != s_mesh_active_duty_cycle) {
        s_mesh_active_duty_cycle = duty;
        uint64_t tsf0 = hal_get_tsf_time(0);
        uint64_t tsf1 = hal_get_tsf_time(1);
        wifi_log(6, 0x1000, 3, "(tbtt)new duty:%d, tsf offset:%lldus",
                 (int)duty, (long long)(tsf0 - tsf1));
    }

    uint32_t keep_low = load_word(mesh_ps_keep_cnx);
    uint32_t keep_high = load_word(mesh_ps_keep_cnx + 4);
    int skip_awake = 0;

    if ((keep_low | keep_high) != 0) {
        uint64_t now = mesh_clock();
        keep_low = load_word(mesh_ps_keep_cnx);
        keep_high = load_word(mesh_ps_keep_cnx + 4);
        uint64_t keep_time = ((uint64_t)keep_high << 32) | keep_low;
        int64_t elapsed_ms = __divdi3((int64_t)(now - keep_time), 1000);
        int32_t elapsed_periods =
            rv32_signed_div((int32_t)(uint32_t)elapsed_ms,
                            (int32_t)interval >> 10);
        skip_awake = elapsed_periods > 30;
    }

    uint32_t awake = 0;
    if (!skip_awake) {
        uint32_t product = interval * s_mesh_active_duty_cycle;
        awake = (uint32_t)((int32_t)product / 100);
    }

    uint32_t next = interval - awake + 1000u * g_mesh_dfs_compensation_ms;
    if ((int32_t)next < 0)
        next = 0;

    store_word(timeout, awake);
    s_mesh_next_awake_tbtt = next;
    s_mesh_is_awake_duty = 1;

    pm_go_to_wake(1, 0);
    ieee80211_hostap_send_beacon_process(0);
    mesh_pm_tbtt_start(interval);

    uint64_t now = mesh_clock();
    store_word(mesh_ps_keep_cnx + 32, (uint32_t)now);
    store_word(mesh_ps_keep_cnx + 36, (uint32_t)(now >> 32));
    return 0;
}
