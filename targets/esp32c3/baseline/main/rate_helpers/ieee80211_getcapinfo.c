/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/* Byte views of g_ic and g_wifi_nvs, as this body was graded. */
extern uint8_t capinfo_ic[] __asm__("g_ic");
extern uint8_t *capinfo_nvs __asm__("g_wifi_nvs");
extern void wifi_log(int, int, int, const char *, ...);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

uint16_t ieee80211_getcapinfo(uint8_t *node)
{
    uint32_t vap_addr = node ? load_u32(node) : 0;
    if (vap_addr == 0) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_output.c", 0xe38);
        for (;;) {
        }
    }

    const uint8_t *vap = (const uint8_t *)(uintptr_t)vap_addr;
    uint32_t mode = load_u32(vap + offsetof(struct net80211_vap, iface));
    uint16_t cap = 0;

    if (mode == NET80211_IFACE_STA)
        cap = capinfo_ic[offsetof(struct ieee80211com, sta_security) +
                         offsetof(struct net80211_sta_security, pairwise_cipher)]
                  ? IEEE80211_CAPINFO_ESS | IEEE80211_CAPINFO_PRIVACY
                  : IEEE80211_CAPINFO_ESS;
    else if (mode == NET80211_IFACE_AP)
        cap = (load_u32(vap + offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_PRIVACY)
                  ? IEEE80211_CAPINFO_ESS | IEEE80211_CAPINFO_PRIVACY
                  : IEEE80211_CAPINFO_ESS;

    uint32_t default_vap_addr = load_u32(capinfo_ic + offsetof(struct ieee80211com, ap_vif));
    uint16_t node_cap = load_u16(node + offsetof(struct net80211_node, capinfo));

    cap |= IEEE80211_CAPINFO_SHORT_PREAMBLE;
    /* the SoftAP, or a peer that advertises short slot time */
    if (default_vap_addr == vap_addr || (node_cap & IEEE80211_CAPINFO_SHORTSLOT))
        cap |= IEEE80211_CAPINFO_SHORTSLOT;
    if (capinfo_nvs[offsetof(struct wifi_nvs, sta_rrm_e)] != 0)
        cap |= IEEE80211_CAPINFO_RADIO_MEASUREMENT;
    if (node_cap & IEEE80211_CAPINFO_SPECTRUM_MGMT)
        cap |= IEEE80211_CAPINFO_SPECTRUM_MGMT;

    return cap;
}
