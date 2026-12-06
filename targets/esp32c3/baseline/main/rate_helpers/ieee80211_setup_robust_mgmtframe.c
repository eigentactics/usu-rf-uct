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
#include "pp/pp.h"

extern struct net80211_key *ieee80211_crypto_encap(
    void *, struct net80211_ebuf *);

/* CCMP/GCMP header inserted between the 802.11 header and the body. */
#define ROBUST_MGMT_CRYPTO_HDR sizeof(struct net80211_ccmp_header)

void ieee80211_setup_robust_mgmtframe(void *node, struct net80211_ebuf *eb)
{
    struct net80211_lldesc *desc = eb->desc;
    uint16_t offset = eb->hdr_len;
    uint8_t *original_frame = desc->buf;

    desc->buf = original_frame + offset + ROBUST_MGMT_CRYPTO_HDR;
    uint8_t *key = (uint8_t *)ieee80211_crypto_encap(node, eb);
    uint32_t *tx = eb->ctrl;

    if (key == NULL) {
        tx[0] &= ~UINT32_C(1);  /* word-0 bit 0 (see esp_wifi_80211_tx) */
        original_frame[offsetof(struct net80211_frame, fc1)] &= (uint8_t)~IEEE80211_FC1_PROTECTED;

        desc = eb->desc;
        uint16_t length = eb->len;
        uint8_t *frame = desc->buf;
        memmove(frame - ROBUST_MGMT_CRYPTO_HDR, frame, length);

        offset = eb->hdr_len;
        desc = eb->desc;
        frame = desc->buf;
        desc->buf = frame - offset - ROBUST_MGMT_CRYPTO_HDR;
    } else {
        desc = eb->desc;
        offset = eb->hdr_len;
        desc->buf = desc->buf - offset;

        /* The cipher ID's low nibble goes in tx control bits 8-11 (enum pp_cipher). */
        uint8_t *cipher = *(uint8_t **)(void *)(
            key + offsetof(struct net80211_key, cipher));
        uint32_t cipher_id = *(const uint32_t *)(const void *)(
            cipher + offsetof(struct net80211_cipher, id)) & UINT32_C(0x0f);
        uint32_t control = *(uint32_t *)((uint8_t *)tx +
            offsetof(struct net80211_txdesc, control));
        control = (control & ~PP_TXDESC_CIPHER_MASK) | (cipher_id << PP_TXDESC_CIPHER_SHIFT);

        uint32_t flags = *(uint32_t *)((uint8_t *)tx +
            offsetof(struct net80211_txdesc, flags));
        *(uint32_t *)((uint8_t *)tx +
            offsetof(struct net80211_txdesc, control)) = control;
        *(uint32_t *)((uint8_t *)tx +
            offsetof(struct net80211_txdesc, flags)) = flags & ~UINT32_C(1);
        ((uint8_t *)tx)[offsetof(struct net80211_txdesc, control)] =
            /* key slot, bit 6 from the interface bit (PP_TXDESC_IFX_MASK,
               bit 19): the SoftAP key flag ieee80211_encap_esfbuf() sets */
            (uint8_t)(*(const uint16_t *)(const void *)key |
                      ((control >> 13) & UINT32_C(0x40)));
    }
}
