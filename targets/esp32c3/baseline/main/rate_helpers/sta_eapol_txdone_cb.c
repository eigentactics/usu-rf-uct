/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void *s_eapol_txdone_cb;
extern uint8_t *ieee80211_get_key(uint32_t);

typedef void (*eapol_txdone_fn)(uint8_t *, uint32_t, uint32_t);

static uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

void sta_eapol_txdone_cb(uint8_t *tx)
{
    uint8_t *sta = load_ptr(g_ic + 16);
    uint8_t *frame = load_ptr(load_ptr(tx + 4) + 4);

    if ((frame[0] & 0x0cu) != 0x08u)
        return;

    uint8_t *info = load_ptr(tx + 44);
    if ((load_u32(info + 16) & 0x00080000u) != 0)
        return;
    if (sta == NULL || load_u32(sta + 152) != 5u)
        return;

    uint32_t crypto_len = 0;
    if ((frame[1] & 0x40u) != 0) {
        uint8_t *key = ieee80211_get_key(4u);
        if (key != NULL)
            crypto_len = load_ptr(key + 160)[4];
    }

    uint8_t fc1 = frame[1];
    uint32_t hdr_len = ((fc1 & 3u) == 3u) ? 30u : 24u;
    if ((frame[0] & 0x8cu) == 0x88u)
        hdr_len += 2u;
    if ((fc1 & 0x80u) != 0)
        hdr_len += 4u;

    info = load_ptr(tx + 44);
    uint32_t len = load_u16(tx + 22);
    len -= (load_u32(info) & 0x00400000u) != 0 ? 8u : 12u;
    len -= crypto_len;

    eapol_txdone_fn cb = (eapol_txdone_fn)s_eapol_txdone_cb;
    if (cb != NULL)
        cb(frame + hdr_len + crypto_len + 8u, len, info[19] != 1u);
}
