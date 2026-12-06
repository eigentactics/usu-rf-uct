/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_hmac_cnt[];
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_dispatch_upto(uint8_t *, uint8_t *, uint16_t);
extern void ampdu_dispatch(uint8_t *, uint8_t *);
extern void ampdu_dispatch_as_many_as_possible(uint8_t *, uint8_t *);
extern void ampdu_dispatch_all(uint8_t *, uint8_t *);
extern void ampdu_process_multicast_address_qos_frame(uint8_t *, uint16_t);
extern void ieee80211_ampdu_start_age_timer(uint32_t);
extern void ic_ebuf_recycle_rx(void *);
extern void ic_reset_rx_ba(uint8_t, uint8_t, uint16_t, uint32_t);

/* Native little-endian accesses to the aligned fields in the RV32 layout. */
typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

int ieee80211_ampdu_reorder(uint8_t *node, uint8_t *rx)
{
    if (node == 0 || rx == 0) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_ht.c", 1690);
        for (;;) {
        }
    }

    uint8_t *frame = load_ptr(load_ptr(rx + 4) + 4);
    if (frame[0] != 0x88)
        return 0;

    uint8_t fc1 = frame[1];
    uint8_t tid = frame[(fc1 & 3u) == 3u ? 30 : 24] & 15u;
    if (tid & 8u) {
        wifi_log(1, 1024, 2, "discard, invalid tid=%d", (unsigned)tid);
        goto recycle;
    }

    uint8_t *ba = load_ptr(node + 616u + 4u * tid);
    if (ba == 0)
        return 0;

    uint32_t flags = load32(ba);
    if (!(flags & 4u))
        return 0;

    uint16_t seqctl = load16(frame + 22);
    if ((seqctl & 15u) || (fc1 & 4u)) {
        wifi_log(1, 1024, 2, "discard: fragments not support, i_seq:0x%x, frag:0x%x", (unsigned)seqctl, (unsigned)(seqctl & 15u));
        goto recycle;
    }

    uint16_t seq = seqctl >> 4;
    if (frame[4] & 1u) {
        ampdu_process_multicast_address_qos_frame(ba, seq);
        return 0;
    }

    store32(ba + 20, load32(ba + 20) + 1u);

    int reset_pending = 0;
    if ((load32(load_ptr(rx + 44)) & 16u) && (flags & 64u)) {
        store32(ba, flags & ~64u);
        reset_pending = 1;
    }

    for (;;) {
        uint16_t start = load16(ba + 12);
        if (start == seq) {
            if (load16(ba + 8) != 0) {
                ampdu_dispatch(node, rx);
                ampdu_dispatch_as_many_as_possible(ba, node);
                return 1;
            }

            store16(ba + 12, (uint16_t)((seq + 1u) & 0xfffu));
            return 0;
        }

        uint16_t window = load16(ba + 14);
        uint32_t delta = ((uint32_t)seq + 4096u - start) & 0xfffu;
        if (delta < window) {
            uint32_t slot_offset = 4u * delta;
            if (load32(load_ptr(ba + 24) + slot_offset) != 0)
                goto recycle;

            if (load16(ba + 8) == 0)
                ieee80211_ampdu_start_age_timer(300000u);

            uint8_t *queue = load_ptr(ba + 24);
            uint16_t length = load16(rx + 22);
            store32(queue + slot_offset, (uint32_t)(uintptr_t)rx);
            store16(ba + 8, (uint16_t)(load16(ba + 8) + 1u));
            store32(ba + 4, load32(ba + 4) + length);
            return 1;
        }

        if (!(delta & 0x800u)) {
            uint16_t next = (uint16_t)(((uint32_t)seq + 4097u - window) & 0xfffu);
            ampdu_dispatch_upto(node, ba, next);
            continue;
        }

        if (reset_pending) {
            ampdu_dispatch_all(node, ba);
            uint16_t initial = load16(ba + 10);
            store16(ba + 12, initial);
            if (((uint32_t)seq + 4096u - initial) & 0x800u) {
                uint16_t next = (uint16_t)(((uint32_t)seq + 4097u -
                                            load16(ba + 14)) & 0xfffu);
                store16(ba + 12, next);
            }
            ic_reset_rx_ba(ba[32], tid, load16(ba + 12), 64u);
            reset_pending = 0;
            continue;
        }

        if (!(load32(load_ptr(rx + 44)) & 16u) && (load32(ba) & 64u)) {
            ampdu_dispatch_all(node, ba);
            store16(ba + 12, seq);
            continue;
        }

        store16(g_hmac_cnt + 56, (uint16_t)(load16(g_hmac_cnt + 56) + 1u));
        goto recycle;
    }

recycle:
    ic_ebuf_recycle_rx(rx);
    return 1;
}
