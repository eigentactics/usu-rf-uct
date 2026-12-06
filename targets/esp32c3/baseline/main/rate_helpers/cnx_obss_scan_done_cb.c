/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void clear_bss_queue(void);
extern int cnx_can_do_obss_scan(void);
extern int cnx_start_obss_scan(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void *ieee80211_getmgtframe(uint8_t **, uint32_t, uint32_t);
extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern int ieee80211_mgmt_output(void *, void *, int);

static void store_u16(uint8_t *dst, uint16_t value)
{
    memcpy(dst, &value, sizeof value);
}

#define IEEE80211_ACTION_CAT_PUBLIC          4
#define IEEE80211_ACTION_PUBLIC_COEX          0  /* 20/40 BSS Coexistence Management */
#define IEEE80211_ELEMID_2040_COEX            72
#define IEEE80211_ELEMID_2040_INTOLERANT      73

void cnx_obss_scan_done_cb(void)
{
    clear_bss_queue();

    struct net80211_node *bss = net80211_sta_vap()->bss;
    uint8_t *body = NULL;

    if (!cnx_can_do_obss_scan()) {
        wifi_log(1, 8, 4, "send ht2040 coex frame: ignore");
        goto restart;
    }

    wifi_log(1, 8, 4, "obss scan done: send ht2040 coexist frame");

    uint32_t channel_mask = bss->obss_intolerant_chans;
    uint32_t coexistence = bss->obss_coex_info;
    if (channel_mask == 0 && coexistence == 0) {
        wifi_log(1, 8, 4, "obss scan done: don't need to send 2040 coexist frame");
        goto restart;
    }

    bss->obss_coex_info = coexistence | UINT32_C(4);

    uint32_t count = 0;
    for (uint32_t bit = 0; bit < 32; ++bit) {
        if (channel_mask & (UINT32_C(1) << bit))
            ++count;
    }

    uint32_t body_len = count + 8;
    uint8_t *frame = ieee80211_getmgtframe(&body, 24, body_len);
    if (frame == NULL) {
        wifi_log(1, 8, 1, "ht2040 coex frame alloc fail");
        goto restart;
    }

    body[0] = IEEE80211_ACTION_CAT_PUBLIC;
    body[2] = IEEE80211_ELEMID_2040_COEX;
    body[1] = IEEE80211_ACTION_PUBLIC_COEX;
    body[3] = 1;
    coexistence = bss->obss_coex_info;
    body[7] = 0;
    body[4] = (uint8_t)coexistence;
    body[5] = IEEE80211_ELEMID_2040_INTOLERANT;
    body[6] = (uint8_t)(count + 1);

    channel_mask = bss->obss_intolerant_chans;
    uint32_t pos = 8;
    for (uint32_t bit = 0; bit < 32; ++bit) {
        if (channel_mask & (UINT32_C(1) << bit))
            body[pos++] = (uint8_t)bit;
    }

    store_u16(frame + 20, 24);
    store_u16(frame + 22, (uint16_t)body_len);
    wifi_log(1, 8, 3, "tx ht2040 coex frame: hdr=%d len=%d chan_num=%d",
             24, (int)(uint16_t)body_len, (int)count);
    ieee80211_set_tx_desc(bss, frame, 7, 0, 0);
    (void)ieee80211_mgmt_output(bss, frame, 208);

restart:
    (void)cnx_start_obss_scan();
}
