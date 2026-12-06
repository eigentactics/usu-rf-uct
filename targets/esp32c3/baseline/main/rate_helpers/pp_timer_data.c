/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "pp/timer.h"

extern int pp_timer_noise_check(struct pp_timer_event *);
extern int pp_timer_tbtt(struct pp_timer_event *);
extern int pp_timer_dream(struct pp_timer_event *);
extern int pp_timer_active(struct pp_timer_event *);
extern int pp_timer_coex_slice(struct pp_timer_event *);
extern int pp_timer_sleep_delay(struct pp_timer_event *);
extern int pp_timer_disconnected_sleep_delay(struct pp_timer_event *);
extern int pp_timer_connectionless_wake_interval(struct pp_timer_event *);
extern int pp_timer_connectionless_wake_window(struct pp_timer_event *);
extern int pp_timer_beacon_monitor(struct pp_timer_event *);
extern int pp_timer_beacon_monitor_tbtt(struct pp_timer_event *);
extern int pp_timer_keep_alive(struct pp_timer_event *);
extern int pp_timer_resample(struct pp_timer_event *);
extern int pp_timer_coex_restart(struct pp_timer_event *);

pp_timer_post_cb_t s_timer_post = NULL;

struct pp_timer_info g_pp_timer_info[PP_TIMER_COUNT + 1] = {
    {PP_TIMER_NOISE_CHECK, pp_timer_noise_check},
    {PP_TIMER_TBTT, pp_timer_tbtt},
    {PP_TIMER_DREAM, pp_timer_dream},
    {PP_TIMER_ACTIVE, pp_timer_active},
    {PP_TIMER_COEX_SLICE, pp_timer_coex_slice},
    {PP_TIMER_SLEEP_DELAY, pp_timer_sleep_delay},
    {PP_TIMER_DISCONNECTED_SLEEP_DELAY, pp_timer_disconnected_sleep_delay},
    {PP_TIMER_CONNECTIONLESS_WAKE_INTERVAL, pp_timer_connectionless_wake_interval},
    {PP_TIMER_CONNECTIONLESS_WAKE_WINDOW, pp_timer_connectionless_wake_window},
    {PP_TIMER_BEACON_MONITOR, pp_timer_beacon_monitor},
    {PP_TIMER_BEACON_MONITOR_TBTT, pp_timer_beacon_monitor_tbtt},
    {PP_TIMER_KEEP_ALIVE, pp_timer_keep_alive},
    {PP_TIMER_RESAMPLE, pp_timer_resample},
    {PP_TIMER_COEX_RESTART, pp_timer_coex_restart},
    {0, NULL},
};
