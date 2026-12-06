/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/chm.h"

void chm_release_lock(void)
{
    struct chm_state *chm = g_chm;

    chm->lock_cancel_ctx = NULL;
    chm->lock_cancel_cb = NULL;
    chm->lock_word = 0;
}
