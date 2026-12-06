/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * Forward the initiator timestamps unchanged to ftm_record_t2t3_cb():
 * (addr2, dialog token, t2 in a2:a3, t3 in a4:a5, RSSI in a6, a7). Retail
 * loads the callback into t1 so that every argument register survives the
 * tail call; with a two-argument prototype the compiler used a5 and replaced
 * t3's high word with the callback address (fixtures/ftm-fix-01).
 */
typedef void (*wdev_record_t2t3_cb_t)(void *, uint32_t, uint64_t, uint64_t, int32_t, uint32_t);
extern wdev_record_t2t3_cb_t g_wdev_record_t2t3_cb;

void wDev_ftm_record_t2t3(void *peer, uint32_t token, uint64_t t2, uint64_t t3,
                          int32_t rssi, uint32_t extra)
{
    wdev_record_t2t3_cb_t callback = g_wdev_record_t2t3_cb;

    if (callback != 0)
        callback(peer, token, t2, t3, rssi, extra);
}
