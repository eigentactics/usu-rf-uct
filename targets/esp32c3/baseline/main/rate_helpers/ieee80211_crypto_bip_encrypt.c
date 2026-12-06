/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint16_t ieee80211w_get_active_igtk_key_id(uint32_t);
extern struct net80211_igtk *ieee80211w_get_igtk_from_keyidx(uint32_t, uint16_t);

/*
 * Append the MMIE to a group-addressed robust management frame and fill in
 * its BIP MIC with the interface's active IGTK.
 */
int ieee80211_crypto_bip_encrypt(uint32_t iface, struct net80211_ebuf *buf, uint32_t cipher)
{
    const size_t mic_len = cipher == NET80211_BIP_CIPHER_CMAC_128 ? 8u : 16u;
    uint8_t *frame = buf->desc->buf;
    uint8_t *body = frame + sizeof(struct net80211_frame);
    uint16_t body_len = buf->len;
    uint8_t *mmie = body + body_len;

    buf->len = (uint16_t)(body_len + IEEE80211_MMIE_MIC_OFF + mic_len);
    mmie[0] = IEEE80211_ELEMID_MMIE;
    mmie[1] = (uint8_t)(mic_len + 8u);

    uint16_t key_id = ieee80211w_get_active_igtk_key_id(iface);
    mmie[3] = (uint8_t)(key_id >> 8);
    mmie[2] = (uint8_t)key_id;
    if (key_id != 4 && key_id != 5)
        return -1;

    struct net80211_igtk *igtk = ieee80211w_get_igtk_from_keyidx(iface, key_id);
    if (igtk == NULL)
        return -1;

    /* Increment the IPN as a 48-bit big-endian counter. */
    uint64_t ipn = 0;
    for (unsigned i = 0; i < IEEE80211_MMIE_IPN_LEN; ++i)
        ipn = (ipn << 8) | igtk->ipn[i];

    ++ipn;
    for (unsigned i = IEEE80211_MMIE_IPN_LEN; i > 0; --i) {
        igtk->ipn[i - 1] = (uint8_t)ipn;
        ipn >>= 8;
    }

    /* Keep the external memcpy calls, including the body copy's return. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(mmie + IEEE80211_MMIE_IPN_OFF, igtk->ipn, IEEE80211_MMIE_IPN_LEN);

    uint8_t *aad = g_osi_funcs_p->_wifi_zalloc((size_t)buf->len + IEEE80211_BIP_AAD_LEN);
    if (aad == NULL)
        return ESP_ERR_NO_MEM;

    aad[0] = frame[0];
    aad[1] = (uint8_t)(frame[1] & IEEE80211_BIP_AAD_FC1_MASK);
    copy(aad + 2, frame + 4, 18);              /* addr1..addr3 */
    void *body_dst = copy(aad + IEEE80211_BIP_AAD_LEN, body,
                          (size_t)buf->len - mic_len);
    size_t aad_len = (size_t)((uintptr_t)body_dst + buf->len - (uintptr_t)aad);

    uint8_t mic[16];
    int result;
    if (cipher == NET80211_BIP_CIPHER_CMAC_128) {
        result = wpa_crypto_funcs.omac1_aes_128(igtk->key, aad, aad_len, mic);
    } else {
        /* Nonce: addr2, then the IPN. */
        uint8_t nonce[12];
        copy(nonce, frame + 10, 6);
        for (unsigned i = 0; i < 6; ++i)
            nonce[6 + i] = igtk->ipn[5 - i];

        result = wpa_crypto_funcs.aes_gmac(
            igtk->key, cipher == NET80211_BIP_CIPHER_GMAC_256 ? 32u : 16u,
            nonce, sizeof nonce, aad, aad_len, mic);
    }

    if (result == 0)
        copy(mmie + IEEE80211_MMIE_MIC_OFF, mic, mic_len);
    else
        wifi_log(1, 32, 1, "MIC computation for BIP Failed(res=%d)", result);

    g_osi_funcs_p->_free(aad);
    return result;
}
