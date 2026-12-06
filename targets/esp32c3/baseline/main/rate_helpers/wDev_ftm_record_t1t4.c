/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Forward the responder timestamps to ftm_record_t1t4_cb(): (peer, dialog
 * token, t1 in a2:a3, t4 in a4:a5, RSSI in a6), with a7 cleared as retail
 * does. All argument registers must survive the tail call, as in
 * wDev_ftm_record_t2t3 (fixtures/ftm-fix-01).
 */
typedef void (*wdev_record_t1t4_cb_t)(void *, uint32_t, uint64_t, uint64_t, int32_t, uint32_t);
extern wdev_record_t1t4_cb_t g_wdev_record_t1t4_cb;

void wDev_ftm_record_t1t4(void *peer, uint32_t token, uint64_t t1, uint64_t t4,
                          int32_t rssi)
{
    wdev_record_t1t4_cb_t cb = g_wdev_record_t1t4_cb;

    if (cb)
        cb(peer, token, t1, t4, rssi, 0);
}
