/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int chm_get_current_band(void);
extern const uint8_t *chm_get_home_channel(void);
extern struct net80211_node *cnx_node_search(const uint8_t *);
extern void ieee80211_update_channel(uint8_t *);

/* IEEE 802.11 element IDs. */
#define IEEE80211_ELEMID_HT2040_COEX        72
#define IEEE80211_ELEMID_HT2040_CHAN_REPORT 73

/* 20/40 BSS Coexistence information field bits. */
#define HT2040_COEX_INTOLERANT  0x02u
#define HT2040_COEX_20MHZ_REQ   0x04u

/* g_ic.ap_phybw value for HT40. */
#define PHYBW_HT40 2

/* ni_flags bit 0: station is associated. */
#define NODE_ASSOCIATED 1u

int public_recv_action_ht2040_coex(uint8_t *unused, const uint8_t *header,
                                  const uint8_t *body, const uint8_t *end)
{
    struct net80211_vap *iface;
    int band;
    uint32_t body_size;
    unsigned coex_len;
    int use_20mhz = 0;
    const uint8_t *ie;

    (void)unused;
    iface = net80211_ap_vap();
    band = chm_get_current_band();

    if (iface == NULL)
        return -1;

    if (band == 1 &&
        (g_ic.ap_phybw[0] != PHYBW_HT40 || (iface->flags_ht & IEEE80211_FHT_USEHT40))) {
        wifi_log(1, 0x4000, 4, "Ignore 20/40 BSS Coexist management frame, since 40 mhz is not enabled");
        return 0;
    }
    if (band == 2 &&
        (g_ic.ap_phybw[1] != PHYBW_HT40 || (iface->flags_ht & IEEE80211_FHT_USEHT40))) {
        wifi_log(1, 0x4000, 4, "Ignore 20/40 BSS Coexist management frame, since 40 mhz is not enabled");
        return 0;
    }

    body_size = (uint32_t)((uintptr_t)end - (uintptr_t)body);
    if (body_size <= 4) {
        wifi_log(1, 0x4000, 4, "Ignore too short 20/40 BSS Coexist management frame");
        return 0;
    }

    coex_len = body[3];
    if (body[2] != IEEE80211_ELEMID_HT2040_COEX || coex_len == 0) {
        wifi_log(1, 0x4000, 4, "Unexpected 20/40 Coexist IE id=%u, len=%u", (unsigned)body[2], (unsigned)coex_len);
        return 0;
    }
    if ((int32_t)body_size <= (int)coex_len + 3) {
        wifi_log(1, 0x4000, 4, "Truncated 20/40 Coexist IE");
        return 0;
    }

    if (body[4] & HT2040_COEX_20MHZ_REQ) {
        const struct net80211_node *node = cnx_node_search(header + 10);
        if (node == NULL || (node->flags & NODE_ASSOCIATED) == 0) {
            wifi_log(1, 0x4000, 4, "Ignore 20/40 BSS Coexist frame from non associated station");
            return 0;
        }
        wifi_log(1, 0x4000, 4, "20mhz BSS width req is set in BSS coexist information field");
        use_20mhz = 1;
    }

    if (body[4] & HT2040_COEX_INTOLERANT) {
        wifi_log(1, 0x4000, 3, "Intolerant bit is set in BSS coexist information field");
        use_20mhz = 1;
    }

    ie = body + 4 + body[3];
    for (;;) {
        int32_t remaining = (int32_t)((uintptr_t)end - (uintptr_t)ie);
        int len;
        const uint8_t *home;

        if (remaining <= 2 || ie[0] != IEEE80211_ELEMID_HT2040_CHAN_REPORT)
            break;
        len = ie[1];
        if (len == 0)
            break;

        wifi_log(1, 0x4000, 4, "IEEE80211_ELEMID_HT2040_CHAN_REPORT");
        if (len >= remaining - 1) {
            wifi_log(1, 0x4000, 3, "Truncated 20/40 Intolerant Channel Report IE");
            break;
        }

        wifi_log(1, 0x4000, 4, "20/40 Bss Intolerant Channel report: Operating class %u", (int)ie[2]);
        home = chm_get_home_channel();

        for (int i = 0; i < len - 1; ++i) {
            int reported = ie[3 + i];
            int primary = home[0];
            int secondary;
            int center;

            if (reported == primary)
                continue;

            if (home[1] == 1 && (uint8_t)(primary - 1) <= 8)
                secondary = primary + 4;
            else
                secondary = primary - 4;

            center = (primary + secondary) / 2;
            if (reported >= center - 5 && reported <= center + 5) {
                wifi_log(1, 0x4000, 4, "20_40 Intolerant channel %d reported", reported);
                use_20mhz = 1;
            }
        }

        ie += len + 2;
    }

    if (use_20mhz) {
        iface->chan[1] = 0;
        ieee80211_update_channel(iface->chan);
    }

    return 0;
}
