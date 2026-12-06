/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/chm.h"

extern void chm_cancel_op(void);

int chm_acquire_lock(uint8_t priority, void (*callback)(void *, int),
                     void *context)
{
    struct chm_state *chm = g_chm;

    if (chm->locked != 0) {
        if (chm->priority < priority)
            return 3;

        chm_cancel_op();
    }

    /* Cancellation may have changed the state pointer. */
    chm = g_chm;
    chm->locked = 1;
    chm->priority = priority;
    chm->lock_cancel_cb = callback;
    chm->lock_cancel_ctx = context;

    return 0;
}
