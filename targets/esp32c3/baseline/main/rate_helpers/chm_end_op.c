/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"

void chm_end_op(int status)
{
    struct chm_state *const chm = g_chm;
    chm_op_cb_t callback = chm->op.end_cb;
    void *callback_arg = chm->op.cb_arg;

    memset(&chm->op, 0, sizeof chm->op);
    chm->op.chan.primary = UINT8_MAX;

    if (callback)
        callback(callback_arg, status);
}
