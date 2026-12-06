/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vap.h"

extern int ieee80211_phy_init(struct net80211_vap *, uint32_t, uint32_t);
extern void ieee80211_crypto_attach(struct ieee80211com *);
extern void ieee80211_proto_attach(struct ieee80211com *);
extern void ieee80211_ht_attach(struct net80211_vap *);
extern void ieee80211_rate_ref_init(void);
extern void ieee80211_scan_attach(struct ieee80211com *);
extern void ieee80211_action_vendor_spec_attach(void);
extern void ieee80211_ftm_attach(void);
extern void ieee80211_user_ie_init(void);
extern void ieee80211_freedom_init(void);
extern void ieee80211_rfid_locp_recv_reset(void);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

/* The retail code accesses every g_ic and VAP field here through volatile loads and stores. */
#define LOAD32(lvalue)  (*(const volatile alias_u32 *)&(lvalue))
#define STORE32(lvalue, value) (*(volatile alias_u32 *)&(lvalue) = (value))
#define LOAD8(lvalue)   (*(const volatile uint8_t *)&(lvalue))

/* Protocol value (g_ic.sta_phymode/ap_phymode) that also attaches HT. */
#define PHYMODE_HT 3

int ieee80211_ifattach(void)
{
    struct ieee80211com *const ic = &g_ic;
    struct net80211_vap *const sta = (struct net80211_vap *)(uintptr_t)LOAD32(ic->sta_vif);
    struct net80211_vap *const ap = (struct net80211_vap *)(uintptr_t)LOAD32(ic->ap_vif);

    if (sta) {
        STORE32(sta->flags_ht, 0);
        int rc = ieee80211_phy_init(sta, 1, LOAD8(ic->sta_phymode[0]));
        if (rc != 0)
            return rc;
    }

    if (ap) {
        STORE32(ap->flags_ht, 0);
        int rc = ieee80211_phy_init(ap, 1, LOAD8(ic->ap_phymode[0]));
        if (rc != 0)
            return rc;
    }

    /* g_ic +0x20 (16-bit) is set to 100; its meaning is not recovered. */
    *(volatile alias_u16 *)&ic->reserved_018[0x20 - 0x18] = 100;
    ieee80211_crypto_attach(ic);
    ieee80211_proto_attach(ic);

    if (sta && LOAD8(ic->sta_phymode[0]) == PHYMODE_HT)
        ieee80211_ht_attach(sta);
    if (ap && LOAD8(ic->ap_phymode[0]) == PHYMODE_HT)
        ieee80211_ht_attach(ap);

    ieee80211_rate_ref_init();
    ieee80211_scan_attach(ic);
    ieee80211_action_vendor_spec_attach();
    ieee80211_ftm_attach();

    STORE32(ic->mesh_enabled, 0);
    STORE32(ic->vnd_lora_ie[0], 0);
    STORE32(ic->vnd_lora_ie[1], 0);

    ieee80211_user_ie_init();
    ieee80211_freedom_init();
    ieee80211_rfid_locp_recv_reset();
    return 0;
}
