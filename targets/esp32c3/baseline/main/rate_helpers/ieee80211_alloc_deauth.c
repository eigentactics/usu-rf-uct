/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"

extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern void wifi_log(int, int, int, const char *, ...);

struct net80211_ebuf *ieee80211_alloc_deauth(void *arg0, void *arg1,
                                             uint16_t reason)
{
    uint8_t *body;
    struct net80211_ebuf *frame;
    uint8_t *descriptor;
    uint8_t *base;
    const uint16_t header_len = sizeof(struct net80211_frame);
    uint16_t frame_len;

    (void)arg0;
    (void)arg1;

    frame = ieee80211_getmgtframe(&body, sizeof(struct net80211_frame),
                                  sizeof(reason));
    if (frame == NULL) {
        wifi_log(1, 64, 2, "m f deauth reason:%d\n",
                 (int)reason);
        return NULL;
    }

    memcpy(body, &reason, sizeof reason);
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, hdr_len),
           &header_len, sizeof header_len);
    memcpy(&descriptor, (uint8_t *)frame +
                        offsetof(struct net80211_ebuf, desc),
           sizeof descriptor);
    memcpy(&base, descriptor + offsetof(struct net80211_lldesc, buf),
           sizeof base);
    frame_len = (uint16_t)((uintptr_t)body - (uintptr_t)base -
                           offsetof(struct net80211_frame, seq_ctrl));
    memcpy((uint8_t *)frame + offsetof(struct net80211_ebuf, len),
           &frame_len, sizeof frame_len);
    return frame;
}
