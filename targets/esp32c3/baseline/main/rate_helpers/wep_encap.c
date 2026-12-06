/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/crypto.h"
#include "net80211/ebuf.h"

extern uint32_t wep[];

typedef uint32_t __attribute__((__may_alias__)) wep_word_t;
typedef uint16_t __attribute__((__may_alias__)) wep_half_t;

int wep_encap(uint8_t *key, uint8_t *packet, uint8_t key_id)
{
    if (packet == 0)
        return 0;

    uint32_t descriptor = *(volatile wep_word_t *)(
        packet + offsetof(struct net80211_ebuf, desc));
    uint32_t overhead = *(volatile wep_word_t *)((uint8_t *)wep +
        offsetof(struct net80211_cipher, header_len));
    volatile wep_word_t *data_slot =
        (volatile wep_word_t *)(uintptr_t)(
            descriptor + offsetof(struct net80211_lldesc, buf));
    uint32_t data_address = *data_slot - overhead;
    *data_slot = data_address;

    volatile wep_half_t *length = (volatile wep_half_t *)(
        packet + offsetof(struct net80211_ebuf, len));
    *length = (uint16_t)((uint32_t)*length + overhead);

    volatile wep_word_t *counter_lo = (volatile wep_word_t *)(
        key + offsetof(struct net80211_key, tx_pn.lo));
    volatile wep_word_t *counter_hi = (volatile wep_word_t *)(
        key + offsetof(struct net80211_key, tx_pn.hi));
    uint32_t old_lo = *counter_lo;
    uint32_t old_hi = *counter_hi;
    uint32_t new_lo = old_lo + UINT32_C(3);
    *counter_lo = new_lo;
    *counter_hi = old_hi + (uint32_t)(new_lo < old_lo);

    volatile uint8_t *iv = (volatile uint8_t *)(uintptr_t)data_address;
    iv[2] = (uint8_t)(new_lo >> 16);
    iv[1] = (uint8_t)(*counter_lo >> 8);
    uint32_t low_byte_source = *counter_lo;
    iv[3] = key_id;
    iv[0] = (uint8_t)low_byte_source;
    return 1;
}
