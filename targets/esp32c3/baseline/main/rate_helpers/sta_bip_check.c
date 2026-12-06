/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
extern uint32_t ieee80211w_get_active_igtk_key_id(uint32_t);
extern int ieee80211_is_action_category_robust(int);
extern int ieee80211_crypto_gmac_decrypt(uint32_t, void *);
extern int ieee80211_crypto_aes_128_cmac_decrypt(uint32_t, void *);

static uint8_t *load_ptr_le32(const uint8_t *p)
{
    uint32_t addr = (uint32_t)p[0]
                  | ((uint32_t)p[1] << 8)
                  | ((uint32_t)p[2] << 16)
                  | ((uint32_t)p[3] << 24);
    return (uint8_t *)(uintptr_t)addr;
}

int sta_bip_check(uint8_t *rx)
{
    const uint8_t *desc = load_ptr_le32(
        rx + offsetof(struct net80211_ebuf, desc));
    const uint8_t *frame = load_ptr_le32(
        desc + offsetof(struct net80211_lldesc, buf));

    switch (frame[offsetof(struct net80211_frame, fc0)] &
            IEEE80211_FC0_SUBTYPE_MASK) {
    case IEEE80211_FC0_SUBTYPE_DISASSOC:
    case IEEE80211_FC0_SUBTYPE_DEAUTH:
        break;
    case IEEE80211_FC0_SUBTYPE_ACTION:
        if (!ieee80211_is_action_category_robust(
                frame[sizeof(struct net80211_frame)]))
            return 0;
        break;
    default:
        return 0;
    }

    if (ieee80211w_get_active_igtk_key_id(0) == UINT16_MAX)
        return 0;

    switch (g_ic.sta_security.mgmt_group_cipher) {
    case NET80211_CIPHER_BIP_GMAC_128:
    case NET80211_CIPHER_BIP_GMAC_256:
        return ieee80211_crypto_gmac_decrypt(0, rx);
    case NET80211_CIPHER_AES_CMAC_128:
        return ieee80211_crypto_aes_128_cmac_decrypt(0, rx);
    default:
        return 0;
    }
}
