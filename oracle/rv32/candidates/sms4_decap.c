/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ieee80211_gettid(const uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static uint8_t *load_ptr32(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_le32(p);
}

int sms4_decap(uint8_t *key, uint8_t *buf, uint32_t hdrlen)
{
    uint8_t *desc = load_ptr32(buf + 4);
    uint8_t tid = ieee80211_gettid(load_ptr32(desc + 4));

    desc = load_ptr32(buf + 4);
    uint8_t *record = key + 8u + 8u * tid;
    uint32_t old_hi = load_le32(record + 4);
    const uint8_t *iv =
        (const uint8_t *)(uintptr_t)(load_le32(desc + 4) + hdrlen);
    uint32_t pn_lo = load_le32(iv + 2);
    uint32_t pn_hi = load_le32(iv + 6);
    uint32_t old_lo = load_le32(record);

    if (old_lo != UINT32_MAX || old_hi != UINT32_MAX) {
        uint32_t diff_lo = pn_lo - old_lo;
        uint32_t diff_hi = pn_hi - old_hi - (uint32_t)(pn_lo < diff_lo);

        if ((pn_lo == old_lo && pn_hi == old_hi) ||
            (diff_hi & UINT32_C(0x8000)) != 0) {
            wifi_log(1u, 4u, 2u,
                     "WAPI: pn err rcv(0x%08x), rcd(0x%08x), not dropped<tid-%d>.\n",
                     (unsigned)pn_lo, (unsigned)old_lo, (int)tid);
        }
    }

    store_le32(record, pn_lo);
    store_le32(record + 4, pn_hi);

    const uint8_t *cipher = load_ptr32(key + 160);
    desc = load_ptr32(buf + 4);
    uint32_t cipher_hdrlen = load_le32(cipher + 4);
    uint32_t data_addr = load_le32(desc + 4);
    uint32_t cipher_trailerlen = load_le32(cipher + 8);
    store_le32(desc + 4, data_addr + hdrlen + cipher_hdrlen);

    uint32_t len = (uint32_t)buf[22] | ((uint32_t)buf[23] << 8);
    len -= cipher_hdrlen + cipher_trailerlen;
    buf[22] = (uint8_t)len;
    buf[23] = (uint8_t)(len >> 8);

    return 1;
}
