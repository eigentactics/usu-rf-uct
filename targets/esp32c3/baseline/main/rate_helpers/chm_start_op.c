/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"

extern void chm_change_channel(void);

int chm_start_op(const uint8_t *op, uint32_t min_duration, uint32_t max_duration,
                 void *start_cb, void *end_cb, void *cb_arg)
{
    struct chm_state *state = g_chm;

    if (state->op.chan.primary != UINT8_MAX)
        return 3;

    state->op.chan.primary = op[0];
    state->op.chan.secondary = op[1];
    state->op.min_duration = min_duration;
    state->op.max_duration = max_duration;
    state->op.start_cb = (chm_op_cb_t)start_cb;
    state->op.end_cb = (chm_op_cb_t)end_cb;
    state->op.cb_arg = cb_arg;
    chm_change_channel();
    return 0;
}
