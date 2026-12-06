/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"
#include "net80211/osi_funcs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void chm_set_current_channel(const uint8_t *);

void chm_change_channel(void)
{
    struct chm_state *const state = g_chm;
    uint8_t *const channel = &state->op.chan.primary;
    void *const arg = state->op.cb_arg;
    chm_op_cb_t const start_op = state->op.start_cb;

    wifi_log(1, 8, 5, "change: chan<%d,%d>, dur<%d,%d>",
             (int)state->op.chan.primary, (int)state->op.chan.secondary,
             (int32_t)state->op.min_duration,
             (int32_t)state->op.max_duration);

    if (!g_osi_funcs_p->_env_is_chip() || state->cur_chan[0] != state->op.chan.primary)
        chm_set_current_channel(channel);

    if (start_op != NULL) {
        wifi_log(1, 8, 5, "enter start op, arg=%p", arg);
        start_op(arg, 0);
    }

    uint32_t min_duration = state->op.min_duration;
    uint32_t max_duration = state->op.max_duration;

    if (min_duration == 0 && max_duration == 0) {
        memset(&state->op, 0, sizeof state->op);
        state->op.chan.primary = UINT8_MAX;
        return;
    }

    /*
     * The timer objects use the current g_chm, but the durations are
     * read from the state captured on entry.
     */
    if (min_duration != 0 && min_duration < max_duration) {
        wifi_log(1, 8, 5, "start min timer");
        g_osi_funcs_p->_timer_disarm(g_chm->min_timer);
        g_osi_funcs_p->_timer_arm(g_chm->min_timer, state->op.min_duration, false);
    }

    wifi_log(1, 8, 5, "start max timer");
    g_osi_funcs_p->_timer_disarm(g_chm->max_timer);
    g_osi_funcs_p->_timer_arm(g_chm->max_timer, state->op.max_duration, false);
}
