/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"

#define EB(f)  offsetof(struct net80211_ebuf, f)
#define LLD(f) offsetof(struct net80211_lldesc, f)
/* Headroom for the 18-byte WAPI (SMS4) security header (pp/pp.h PP_CIPHER_SMS4). */
#define WAPI_HDR_LEN 18u

extern void *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);

uint8_t *ieee80211_wapi_alloc_tx_buf(uint32_t arg0, uint32_t arg1)
{
    uint8_t *buf = ic_ebuf_alloc(arg0 - WAPI_HDR_LEN, 1u, arg1 + WAPI_HDR_LEN);
    if (buf == NULL)
        return NULL;

    uint8_t *desc;
    memcpy(&desc, buf + EB(desc), sizeof desc);

    uint32_t word;
    memcpy(&word, desc + LLD(buf), sizeof word);
    word += WAPI_HDR_LEN;
    memcpy(desc + LLD(buf), &word, sizeof word);

    uint16_t field;
    memcpy(&field, buf + EB(len), sizeof field);
    field = (uint16_t)(field - WAPI_HDR_LEN);
    memcpy(buf + EB(len), &field, sizeof field);

    memcpy(&word, desc + LLD(ctrl), sizeof word);
    const uint32_t mask = LLDESC_SIZE_M;
    word = (word & ~mask) | (((word & mask) - WAPI_HDR_LEN) & mask);
    memcpy(desc + LLD(ctrl), &word, sizeof word);

    return buf;
}
