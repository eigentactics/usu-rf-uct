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

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* The low halfword of net80211_txdesc.control, rewritten in place. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));

#define CCMP_MIC_LEN 8u
#define CCMP_HDR_LEN 8u

/*
 * Encrypt a management frame in place with the wpa_crypto_funcs CCMP
 * callback, using the key's next transmit PN.
 */
int ieee80211_ccmp_encrypt(struct net80211_ebuf *tx, struct net80211_key *key)
{
    uint32_t old_lo = key->tx_pn.lo;
    uint32_t hi = key->tx_pn.hi;
    uint32_t lo = old_lo + 1u;
    hi += (uint32_t)(lo < old_lo);
    key->tx_pn.lo = lo;
    key->tx_pn.hi = hi;

    uint8_t *frame = tx->desc->buf;
    /* PN5 (most significant) first, as the callback expects. */
    uint8_t pn[6] = {
        (uint8_t)(hi >> 8),
        (uint8_t)hi,
        (uint8_t)(lo >> 24),
        (uint8_t)(lo >> 16),
        (uint8_t)(lo >> 8),
        (uint8_t)lo
    };
    if ((lo | hi) == 0)
        pn[5] = 1;

    size_t len = (size_t)tx->len + tx->hdr_len;
    size_t out_len;
    uint8_t *out = wpa_crypto_funcs.ccmp_encrypt(key->key_data, frame, len,
                                                 sizeof(struct net80211_frame),
                                                 pn, 0, &out_len);

    if (out == NULL) {
        wifi_log(1, 64, 1, "Failed to encrypt CCMP frame");
        return 0;
    }

    memcpy(frame, out, out_len);
    g_osi_funcs_p->_free(out);

    uint16_t old_length = tx->len;
    struct net80211_txdesc *desc = tx->txdesc;
    tx->len = (uint16_t)(old_length + CCMP_HDR_LEN + CCMP_MIC_LEN);
    desc->flags &= ~UINT32_C(1);
    alias_u16 *control = (alias_u16 *)&desc->control;
    *control = (uint16_t)((*control & 0xf000u) | 0x00c0u);

    return 0;
}
