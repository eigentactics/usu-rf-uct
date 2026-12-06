/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern struct net80211_igtk *ieee80211w_get_igtk_from_keyidx(uint32_t, uint16_t);

/* Use alternate C identifiers to keep these as external calls. */
extern void *retail_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int retail_memcmp(const void *, const void *, size_t) __asm__("memcmp");

/* MMIE with an 8-byte MIC: ID, length 16, key ID, IPN, MIC. */
#define CMAC_MMIE_LEN sizeof(struct net80211_cmac_mmie)
#define CMAC_MIC_LEN  sizeof(((struct net80211_cmac_mmie *)0)->mic)

/* Verify a BIP-CMAC-128 protected group-addressed management frame. */
int ieee80211_crypto_aes_128_cmac_decrypt(uint32_t context, struct net80211_ebuf *rx)
{
    uint16_t len = rx->len;
    if (len <= CMAC_MMIE_LEN + 1u)
        return ESP_ERR_INVALID_SIZE;

    uint8_t *frame = rx->desc->buf;
    uint8_t *body = frame + sizeof(struct net80211_frame);
    uint8_t *mmie = body + len - CMAC_MMIE_LEN;

    if (mmie[0] != IEEE80211_ELEMID_MMIE || mmie[1] != CMAC_MMIE_LEN - 2u) {
        wifi_log(1, 32, 1, "Invalid MMIE");
        return -1;
    }

    uint16_t key_id = (uint16_t)(mmie[2] | ((uint16_t)mmie[3] << 8));
    if (key_id != IEEE80211_IGTK_KEYID_MIN &&
        key_id != IEEE80211_IGTK_KEYID_MAX) {
        wifi_log(1, 32, 1, "Invalid MMIE");
        return -1;
    }

    struct net80211_igtk *igtk = ieee80211w_get_igtk_from_keyidx(context, key_id);
    uint8_t *stored_ipn = igtk->ipn;
    const uint8_t *received_ipn = mmie + IEEE80211_MMIE_IPN_OFF;

    if (retail_memcmp(received_ipn, stored_ipn, IEEE80211_MMIE_IPN_LEN) <= 0) {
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
    retail_memcpy(aad + 2,
                  frame + offsetof(struct net80211_frame, addr1),
                  offsetof(struct net80211_frame, seq_ctrl) -
                      offsetof(struct net80211_frame, addr1));
    /* Leave the MIC field zeroed by zalloc. */
    retail_memcpy(aad + IEEE80211_BIP_AAD_LEN, body, (size_t)rx->len - CMAC_MIC_LEN);

    uint8_t mic[16];
    int res = wpa_crypto_funcs.omac1_aes_128(igtk->key, aad, aad_len, mic);

    if (res != 0) {
        wifi_log(1, 32, 1, "MIC computation for BIP Failed(res=%d)", res);
    } else {
        res = retail_memcmp(mic, mmie + IEEE80211_MMIE_MIC_OFF, CMAC_MIC_LEN);
        if (res != 0) {
            wifi_log(1, 32, 1,
                     "MIC mismatch for the Bcast Mgmt frame(res=%d)", res);
        } else {
            retail_memcpy(stored_ipn, received_ipn, IEEE80211_MMIE_IPN_LEN);
        }
    }

    g_osi_funcs_p->_free(aad);
    return res;
}
