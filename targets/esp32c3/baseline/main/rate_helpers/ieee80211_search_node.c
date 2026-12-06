/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/frame.h"
#include "net80211/output.h"

extern void *cnx_node_search(const uint8_t *);
extern int ieee80211_is_tx_allowed(void *, int);

static void *load_pointer(const uint8_t *base, unsigned offset)
{
    void *value;
    memcpy(&value, base + offset, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *base, unsigned offset)
{
    uint32_t value;
    memcpy(&value, base + offset, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *base, unsigned offset)
{
    uint16_t value;
    memcpy(&value, base + offset, sizeof value);
    return value;
}

void *ieee80211_search_node(uint32_t ifx, const uint8_t *frame,
                            uint32_t *status)
{
    uint8_t *iface;
    uint8_t *node;
    int tx_flag = 0;

    if (g_ic.hmac_stopped != 0) {
        *status = ESP_ERR_WIFI_NOT_STARTED;
        return NULL;
    }

    if (ifx > 1) {
        *status = ESP_ERR_WIFI_IF;
        return NULL;
    }

    iface = load_pointer((const uint8_t *)&g_ic,
                         offsetof(struct ieee80211com, sta_vif) + 4 * ifx);
    if (iface == NULL) {
        *status = ESP_ERR_WIFI_CONN;
        return NULL;
    }

    if (load_u32(iface, offsetof(struct net80211_vap, state)) !=
        NET80211_S_RUN) {
        *status = ESP_ERR_WIFI_STATE;
        return NULL;
    }

    if (ifx == 0)
        node = load_pointer(iface, offsetof(struct net80211_vap, bss));
    else if (frame != NULL)
        node = cnx_node_search(frame);
    else
        node = NULL;

    if (node == NULL ||
        (load_u16(node, offsetof(struct net80211_node, associd)) == 0 &&
         (load_u32(node, offsetof(struct net80211_node, flags)) &
          0x00020000u) != 0)) {
        *status = ESP_ERR_WIFI_NOT_ASSOC;
        return NULL;
    }

    if (frame != NULL) {
        uint32_t ether_type =
            ((uint32_t)frame[offsetof(struct net80211_ether_header, type)] << 8) |
            frame[offsetof(struct net80211_ether_header, type) + 1];
        tx_flag = ether_type == NET80211_ETHERTYPE_EAPOL ||
                  ether_type == NET80211_ETHERTYPE_WAI;
    }

    if (ieee80211_is_tx_allowed(node, tx_flag) == 0) {
        *status = ESP_ERR_WIFI_TX_DISALLOW;
        return NULL;
    }

    return node;
}
