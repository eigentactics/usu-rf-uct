/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t roundup2(uint32_t, uint32_t);
extern uint8_t *ieee80211_alloc_tx_buf(uint32_t, uint32_t, uint32_t);
extern uint8_t *ieee80211_add_action_vendor_spec_esp(uint8_t *, uint8_t);
extern uint8_t *ieee80211_add_ie_vendor_esp_now(uint8_t *, const uint8_t *,
                                              uint32_t);

typedef uint32_t __attribute__((__may_alias__)) avs_word;
typedef uint16_t __attribute__((__may_alias__)) avs_half;

static inline uint32_t avs_load32(const uint8_t *base, size_t offset)
{
    return *(const volatile avs_word *)(base + offset);
}

static inline uint16_t avs_load16(const uint8_t *base, size_t offset)
{
    return *(const volatile avs_half *)(base + offset);
}

static inline uint8_t avs_load8(const uint8_t *base, size_t offset)
{
    return *(const volatile uint8_t *)(base + offset);
}

static inline void avs_store32(uint8_t *base, size_t offset, uint32_t value)
{
    *(volatile avs_word *)(base + offset) = value;
}

static inline void avs_store16(uint8_t *base, size_t offset, uint16_t value)
{
    *(volatile avs_half *)(base + offset) = value;
}

static inline void avs_store8(uint8_t *base, size_t offset, uint8_t value)
{
    *(volatile uint8_t *)(base + offset) = value;
}

static inline uint8_t *avs_load_ptr(const uint8_t *base, size_t offset)
{
    return (uint8_t *)(uintptr_t)avs_load32(base, offset);
}

void *ieee80211_alloc_action_vendor_spec(void *arg0, void *arg1,
                                        const uint8_t *payload,
                                        uint32_t payload_len, uint8_t *key)
{
    (void)arg0;
    (void)arg1;

    uint32_t ie_count = 1;
    if (payload_len > 250u) {
        /* The addition wraps at 32 bits before the signed RV32 DIV. */
        uint32_t sum = payload_len + 249u;
        int32_t dividend = (int32_t)(sum & UINT32_C(0x7fffffff));
        if (sum & UINT32_C(0x80000000))
            dividend += INT32_MIN;
        ie_count = (uint8_t)(dividend / 250);
    }

    uint32_t overhead = 8;
    if (key != NULL) {
        const uint8_t *cipher = avs_load_ptr(key, 160);
        if (cipher != NULL)
            overhead += avs_load32(cipher, 4);
    }

    uint32_t body_len = 7u * ie_count + payload_len + overhead;
    uint32_t alloc_len = roundup2(body_len + 24u, 4);
    uint8_t *tx = ieee80211_alloc_tx_buf(0, alloc_len, 0);
    if (tx == NULL)
        return NULL;

    uint8_t *storage = avs_load_ptr(tx, 4);
    uint8_t *frame = avs_load_ptr(storage, 4);
    avs_store16(tx, 22, (uint16_t)body_len);

    uint8_t *body = frame + 24;
    if (key != NULL && avs_load_ptr(key, 160) != NULL) {
        uint32_t old_lo = avs_load32(key, 152);
        uint32_t hi = avs_load32(key, 156);
        uint32_t lo = old_lo + 1u;
        hi += (lo < old_lo);
        avs_store32(key, 156, hi);
        avs_store32(key, 152, lo);

        avs_store8(frame, 24, (uint8_t)lo);
        uint32_t reloaded_lo = avs_load32(key, 152);
        avs_store8(frame, 26, 0);
        avs_store8(frame, 25, (uint8_t)(reloaded_lo >> 8));
        avs_store8(frame, 27, (uint8_t)((avs_load8(key, 185) << 6) | 32u));
        avs_store8(frame, 28, (uint8_t)avs_load16(key, 154));
        avs_store8(frame, 29, avs_load8(key, 155));
        avs_store8(frame, 30, (uint8_t)avs_load32(key, 156));
        avs_store8(frame, 31, (uint8_t)(avs_load32(key, 156) >> 8));

        const uint8_t *cipher = avs_load_ptr(key, 160);
        body = (uint8_t *)((uintptr_t)body + avs_load32(cipher, 4));
    }

    uint8_t *end = ieee80211_add_action_vendor_spec_esp(body, 0);
    end = ieee80211_add_ie_vendor_esp_now(end, payload, payload_len);

    avs_store16(tx, 20, 24);
    storage = avs_load_ptr(tx, 4);
    frame = avs_load_ptr(storage, 4);
    avs_store16(tx, 22, (uint16_t)((uintptr_t)end - ((uintptr_t)frame + 24u)));
    return tx;
}
