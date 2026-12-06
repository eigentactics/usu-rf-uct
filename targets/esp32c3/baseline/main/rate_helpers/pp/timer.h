/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libpp.a(pp_timer.o) timer IDs: the index of each handler in
 * g_pp_timer_info (pp_timer_data.c, copied from the retail .data), which
 * pp_timer_do_process() dispatches on.
 */
#ifndef PP_TIMER_H
#define PP_TIMER_H

#include <stdint.h>

typedef int (*pp_timer_post_cb_t)(uint32_t event, uint32_t timer_id, void *arg);

/*
 * The heap message a timer post delivers to pp_timer_do_process(), which
 * matches the low byte of `id` against g_pp_timer_info, calls the handler
 * and releases the message with _free. Each handler passes `arg` (the
 * pp_timer_process() argument) to its timeout function.
 */
struct pp_timer_event {
    uint32_t id;    /* enum pp_timer_id; only the low byte is compared */
    void *arg;
};

struct pp_timer_info {
    uint32_t id;    /* enum pp_timer_id; only the low byte is compared */
    int (*handler)(struct pp_timer_event *event);
};

/* Handlers for PP_TIMER_NOISE_CHECK..PP_TIMER_COEX_RESTART and a zero
   terminator. */
#define PP_TIMER_COUNT 14
extern struct pp_timer_info g_pp_timer_info[PP_TIMER_COUNT + 1];

_Static_assert(sizeof(struct pp_timer_event) == 8, "timer event size");
_Static_assert(sizeof(struct pp_timer_info) == 8, "g_pp_timer_info entry size");

enum pp_timer_id {
    PP_TIMER_NOISE_CHECK = 0,
    PP_TIMER_TBTT = 1,
    PP_TIMER_DREAM = 2,
    PP_TIMER_ACTIVE = 3,
    PP_TIMER_COEX_SLICE = 4,
    PP_TIMER_SLEEP_DELAY = 5,
    PP_TIMER_DISCONNECTED_SLEEP_DELAY = 6,
    PP_TIMER_CONNECTIONLESS_WAKE_INTERVAL = 7,
    PP_TIMER_CONNECTIONLESS_WAKE_WINDOW = 8,
    PP_TIMER_BEACON_MONITOR = 9,
    PP_TIMER_BEACON_MONITOR_TBTT = 10,
    PP_TIMER_KEEP_ALIVE = 11,
    PP_TIMER_RESAMPLE = 12,
    PP_TIMER_COEX_RESTART = 13,
};

int pp_timer_process(uint32_t timer_id, void *arg);
void pp_timer_register_post_cb(pp_timer_post_cb_t cb);

#endif
