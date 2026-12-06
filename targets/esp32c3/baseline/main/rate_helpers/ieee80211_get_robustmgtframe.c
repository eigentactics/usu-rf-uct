/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/node.h"
#include "net80211/nvs.h"

extern struct net80211_ebuf *ieee80211_getmgtframe(
    uint8_t **, uint32_t, uint32_t);
extern uint32_t ieee80211_get_cipher_mic_len(uint32_t);

struct net80211_ebuf *ieee80211_get_robustmgtframe(
    uint8_t **frame, uint32_t headroom, uint32_t length,
    struct net80211_node *node)
{
    const uint8_t group = node->macaddr[0] & 1u;
    const uint8_t protected_mgmt = node->pmf_enabled;

    if (group) {
        length += IEEE80211_MMIE_MIC_OFF;  /* MMIE ahead of its MIC */
        length += ieee80211_get_cipher_mic_len(g_wifi_nvs->ap_p_cipher);
    } else if (protected_mgmt) {
        headroom += sizeof(struct net80211_ccmp_header);
        length += ieee80211_get_cipher_mic_len(
            ((const uint8_t *)node)[offsetof(struct net80211_node, pairwise_cipher)]);
    }

    return ieee80211_getmgtframe(frame, headroom, length);
}
