/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/cnx.h"

extern void *g_cnx_probe_rc_list_cb;

extern void chm_return_home_channel(void);
extern void chm_release_lock(void);

void cnx_traverse_rc_lis_done(uint32_t unused, void *arg)
{
    typedef void (*completion_fn)(uint32_t, void *);
    void *record = g_cnx_probe_rc_list_cb;
    (void)unused;

    g_cnxMgr.rc_next = 0;
    chm_return_home_channel();
    chm_release_lock();

    if (record != NULL) {
        completion_fn complete;
        memcpy(&complete, record, sizeof complete);
        complete(0, arg);
    }
}
