/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct net80211_igtk *ieee80211w_get_igtk_from_keyidx(uint32_t, uint16_t);

/* Keep these as external calls even when builtins are enabled. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");

/* MMIE with a 16-byte MIC: ID, length 24, key ID, IPN, MIC. */
#define GMAC_MMIE_LEN sizeof(struct net80211_gmac_mmie)
#define GMAC_MIC_LEN  sizeof(((struct net80211_gmac_mmie *)0)->mic)

/* Verify a BIP-GMAC protected group-addressed management frame. */
int ieee80211_crypto_gmac_decrypt(uint32_t context, struct net80211_ebuf *rx)
{
    uint16_t len = rx->len;
    if (len <= GMAC_MMIE_LEN + 1u)
        return ESP_ERR_INVALID_SIZE;

    uint8_t *frame = rx->desc->buf;
    const uint8_t *body = frame + sizeof(struct net80211_frame);
    const uint8_t *end = body + len;
    const uint8_t *mmie = end - GMAC_MMIE_LEN;

    if (mmie[0] != IEEE80211_ELEMID_MMIE || mmie[1] != GMAC_MMIE_LEN - 2u) {
        wifi_log(1, 32, 1, "Invalid MMIE");
        return -1;
    }

    uint16_t key_id = (uint16_t)(mmie[2] | ((unsigned)mmie[3] << 8));
    if (key_id != IEEE80211_IGTK_KEYID_MIN &&
        key_id != IEEE80211_IGTK_KEYID_MAX) {
        wifi_log(1, 32, 1, "Invalid MMIE");
        return -1;
    }

    struct net80211_igtk *igtk = ieee80211w_get_igtk_from_keyidx(context, key_id);
    uint8_t *saved_ipn = igtk->ipn;
    const uint8_t *ipn = mmie + IEEE80211_MMIE_IPN_OFF;
    if (call_memcmp(ipn, saved_ipn, IEEE80211_MMIE_IPN_LEN) <= 0) {
        wifi_log(1, 32, 1, "BIP replay detected");
        return -1;
    }

    size_t aad_len = (size_t)rx->len + IEEE80211_BIP_AAD_LEN;
    uint8_t *aad = g_osi_funcs_p->_wifi_zalloc(aad_len);
    if (aad == NULL)
        return ESP_ERR_NO_MEM;

    aad[0] = frame[offsetof(struct net80211_frame, fc0)];
    aad[1] = (uint8_t)(frame[offsetof(struct net80211_frame, fc1)] &
                       IEEE80211_BIP_AAD_FC1_MASK);
    call_memcpy(aad + 2,
                frame + offsetof(struct net80211_frame, addr1),
                offsetof(struct net80211_frame, seq_ctrl) -
                    offsetof(struct net80211_frame, addr1));

    /* Leave the MIC field zeroed by zalloc. */
    size_t body_copy_len = (size_t)rx->len - GMAC_MIC_LEN;
    call_memcpy(aad + IEEE80211_BIP_AAD_LEN, body, body_copy_len);

    /* Nonce: addr2, then the IPN in reverse (most significant byte first). */
    _Alignas(4) uint8_t nonce[12];
    _Alignas(4) uint8_t mic[16];
    call_memcpy(nonce, frame + offsetof(struct net80211_frame, addr2),
                sizeof(((struct net80211_frame *)0)->addr2));
    for (unsigned i = 0; i < 6; ++i)
        nonce[6 + i] = ipn[5 - i];

    size_t key_len = g_ic.sta_security.mgmt_group_cipher == NET80211_BIP_CIPHER_GMAC_256 ? 32 : 16;
    int res = wpa_crypto_funcs.aes_gmac(igtk->key, key_len, nonce, sizeof nonce,
                                        aad, aad_len, mic);
    if (res != 0) {
        wifi_log(1, 32, 1, "MIC computation for BIP Failed(res=%d)", res);
    } else {
        res = call_memcmp(mic, end - GMAC_MIC_LEN, sizeof mic);
        if (res != 0) {
            wifi_log(1, 32, 1,
                     "MIC mismatch for the Bcast Mgmt frame(res=%d)", res);
        } else {
            call_memcpy(saved_ipn, ipn, IEEE80211_MMIE_IPN_LEN);
        }
    }

    g_osi_funcs_p->_free(aad);
    return res;
}
