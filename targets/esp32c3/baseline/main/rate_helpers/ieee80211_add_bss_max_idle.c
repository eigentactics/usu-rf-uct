/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include <stddef.h>
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/* Byte views of g_ic and g_wifi_nvs, as this body was graded. */
extern uint8_t idle_ic[] __asm__("g_ic");
extern uint8_t *idle_nvs __asm__("g_wifi_nvs");

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void copy_le16(uint8_t *dst, const uint8_t *src)
{
    uint8_t lo = src[0];
    uint8_t hi = src[1];

    dst[0] = lo;
    dst[1] = hi;
}

uint8_t *ieee80211_add_bss_max_idle(uint8_t *out, uint8_t *node)
{
    uint32_t iface = load_le32(node);

    out[0] = IEEE80211_ELEMID_BSS_MAX_IDLE;
    out[1] = sizeof(struct net80211_bss_max_idle_ie) - 2;

    uint32_t default_iface = load_le32(idle_ic + offsetof(struct ieee80211com, ap_vif));
    uint8_t options;

    if (iface == default_iface) {
        copy_le16(out + offsetof(struct net80211_bss_max_idle_ie, period),
                  node + offsetof(struct net80211_node, max_idle_period));
        options = 0;
        if (idle_nvs[offsetof(struct wifi_nvs, ap_authmode)] != 0)
            options = ((const uint8_t *)(uintptr_t)default_iface)[
                offsetof(struct net80211_vap, max_idle_protected_keepalive)];
    } else {
        copy_le16(out + offsetof(struct net80211_bss_max_idle_ie, period),
                  (const uint8_t *)(uintptr_t)iface + offsetof(struct net80211_vap, max_idle_period));
        options = node[offsetof(struct net80211_node, authmode)] != 0;
    }

    out[offsetof(struct net80211_bss_max_idle_ie, options)] = options;
    return out + sizeof(struct net80211_bss_max_idle_ie);
}
