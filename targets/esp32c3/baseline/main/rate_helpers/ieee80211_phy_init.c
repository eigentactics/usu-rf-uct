/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

extern uint8_t *ieee80211_phy_init_nvs __asm__("g_wifi_nvs");
extern int ieee80211_setup_ratetable(uint8_t *, uint32_t, uint32_t);
extern void ic_trc_update_ifx_phy_mode(int, int);
extern void wDev_enable_low_rate(void);
extern void wDev_disable_low_rate(void);
extern void esp_wifi_vnd_lora_enable(int);
extern void esp_wifi_vnd_lora_disable(int);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Preserve aligned word accesses to fields exposed through byte pointers. */
typedef uint32_t phy_word_t __attribute__((__may_alias__));

int ieee80211_phy_init(uint8_t *iface, uint32_t selector, uint32_t mode)
{
    const uint32_t primary_addr =
        *(const volatile phy_word_t *)(NET80211_IC_BYTES +
                                       NET80211_IC_OFFSET(sta_vif));

    if (iface == 0) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_phy.c", 202);
        for (;;) {
        }
    }

    const int rc = ieee80211_setup_ratetable(iface, selector, mode);
    if (rc != 0)
        return rc;

    const int ifx = primary_addr != (uintptr_t)iface;
    ic_trc_update_ifx_phy_mode(ifx, mode == NET80211_PHY_LR ? 6 : 0);

    volatile phy_word_t *const flags =
        (volatile phy_word_t *)(iface + offsetof(struct net80211_vap, flags));
    uint32_t value = *flags;
    if (mode == NET80211_PHY_11BG || mode == NET80211_PHY_11BGN)
        value |= NET80211_VAP_F_WME;
    else
        value &= ~NET80211_VAP_F_WME;
    *flags = value;

    if (selector == 1u) {
        uint8_t *volatile *const nvs_slot = &ieee80211_phy_init_nvs;
        const volatile uint8_t *nvs = *nvs_slot;

        if (nvs[offsetof(struct wifi_nvs, sta_lowrate)] != 0 ||
            nvs[offsetof(struct wifi_nvs, ap_lowrate)] != 0)
            wDev_enable_low_rate();
        else
            wDev_disable_low_rate();

        nvs = *nvs_slot;
        if (nvs[ifx == 0 ? offsetof(struct wifi_nvs, sta_lowrate)
                         : offsetof(struct wifi_nvs, ap_lowrate)] != 0)
            esp_wifi_vnd_lora_enable(ifx);
        else
            esp_wifi_vnd_lora_disable(ifx);
    }

    return rc;
}
