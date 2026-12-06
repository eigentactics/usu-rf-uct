/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/mac_regs.h"
#include "pp/pp.h"
#include "pp/trc.h"
#include "pp/wdev.h"

/* struct pp_rx_fragment, lmacConfMib, g_lmac_cnt and pTxRx under local
   names, keeping this body's byte views and declared sizes. */
extern uint8_t s_fragment[sizeof(struct pp_rx_fragment)];
extern uint8_t rx_conf_mib[64] __asm__("lmacConfMib");
extern uint8_t rx_lmac_cnt[256] __asm__("g_lmac_cnt");
extern void *rx_txrx __asm__("pTxRx");
extern void *s_michael_mic_failure_cb;

extern void ppRecycleRxPkt(uint32_t pkt);
extern uint32_t ic_get_ptk_alg(uint32_t ifidx);
extern uint32_t pp_hdrsize(const uint8_t *frame);
extern uint32_t pp_gettid(const uint8_t *frame);
extern uint32_t ic_obtain_key(uint32_t ifidx, uint32_t alg, uint32_t index,
                              const uint8_t *addr, uint8_t *key, uint32_t size);
extern void ppCalTkipMic(const uint8_t *key, uint32_t pkt, uint32_t hdrlen,
                        uint8_t *mic);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Use the external routines even when the copy or comparison size is constant. */
extern void *rx_copy(void *, const void *, size_t) __asm__("memcpy");
extern int rx_compare(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t rx_u16 __attribute__((__may_alias__));
typedef uint32_t rx_u32 __attribute__((__may_alias__));

#define RX_INLINE static inline __attribute__((__always_inline__))

RX_INLINE uint8_t *rx_ptr(uint32_t addr)
{
    return (uint8_t *)(uintptr_t)addr;
}

RX_INLINE uint8_t rx_load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

RX_INLINE uint16_t rx_load16(const void *p)
{
    return *(const volatile rx_u16 *)p;
}

RX_INLINE uint32_t rx_load32(const void *p)
{
    return *(const volatile rx_u32 *)p;
}

RX_INLINE void rx_store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

RX_INLINE void rx_store16(void *p, uint16_t value)
{
    *(volatile rx_u16 *)p = value;
}

RX_INLINE void rx_store32(void *p, uint32_t value)
{
    *(volatile rx_u32 *)p = value;
}

#define FRAG(field) (s_fragment + offsetof(struct pp_rx_fragment, field))
#define EB(p, field) ((p) + offsetof(struct esf_buf, field))
#define WH(p, field) ((p) + offsetof(struct net80211_frame, field))
/* The RX buffer header (struct wdev_rx_ctrl) at the start of esf_buf.data. */
#define RX_CTRL(p, field) ((p) + offsetof(struct wdev_rx_ctrl, field))

RX_INLINE void rx_clear_fragment(void)
{
    rx_store32(FRAG(pkt), 0);
    rx_store16(FRAG(len), 0);
    rx_store32(FRAG(pn_lo), 0);
    rx_store32(FRAG(pn_hi), 0);
}

__attribute__((__section__(".wifirxiram.25")))
uint32_t ppRxFragmentProc(uint32_t pkt)
{
    const char *reject; /* retail shares one wifi_log call between both rejections */
    uint32_t saved = rx_load32(FRAG(pkt));

    if (saved != 0) {
        /* The cached fragment ages out after rx_frag_lifetime TU from its
           receive time (struct wdev_rx_info, in the esf_buf's txdesc slot). */
        uint32_t now = rx_load32(rx_ptr(WIFI_MAC_CLOCK_REG));
        uint8_t *stamp = rx_ptr(rx_load32(EB(rx_ptr(saved), txdesc)));
        uint32_t elapsed = now - rx_load32(stamp + offsetof(struct wdev_rx_info, timestamp));
        uint32_t timeout =
            rx_load32(rx_conf_mib + offsetof(struct lmac_conf_mib, rx_frag_lifetime)) << 10;

        if (elapsed > timeout) {
            ppRecycleRxPkt(saved);
            rx_clear_fragment();
        }
    }

    if (pkt == 0)
        return 0;

    uint8_t *packet = rx_ptr(pkt);
    uint8_t *link = rx_ptr(rx_load32(EB(packet, desc)));
    uint32_t iface = rx_load32(EB(packet, trc));
    uint8_t *frame = rx_ptr(rx_load32(link + offsetof(struct pp_lldesc, buf)));
    uint32_t ifidx = iface ? rx_load8(rx_ptr(iface) + offsetof(struct trc, ifx)) : 0;
    uint32_t alg = ic_get_ptk_alg(ifidx);

    if (rx_load8(WH(frame, fc0)) & IEEE80211_FC0_TYPE_CTL)
        return pkt;

    uint8_t fc1 = rx_load8(WH(frame, fc1));
    uint16_t seq = rx_load16(WH(frame, seq_ctrl));
    unsigned frag = seq & PP_SEQ_FRAG_MASK;
    unsigned more = fc1 & PP_FC1_MORE_FRAG;

    if (frag == 0 && more == 0)
        return pkt;

    if (rx_load8(WH(frame, addr1)) & 1u) {
        reject = "reject multicast/broadcast fragment\n";
        goto log_and_drop;
    }

    rx_store16(rx_lmac_cnt + offsetof(struct lmac_cnt, rx_frag),
               (uint16_t)(rx_load16(rx_lmac_cnt + offsetof(struct lmac_cnt, rx_frag)) + 1u));

    uint16_t hdrlen = (uint16_t)pp_hdrsize(frame);
    link = rx_ptr(rx_load32(EB(packet, desc)));
    uint8_t *desc = rx_ptr(rx_load32(EB(packet, data)));
    uint8_t *data = rx_ptr(rx_load32(link + offsetof(struct pp_lldesc, buf)));
    uint16_t payload_len;
    uint32_t pn_lo = 0, pn_hi = 0;
    unsigned check_pn = 0;

    if (fc1 & PP_FC1_PROTECTED) {
        uint32_t len = rx_load32(RX_CTRL(desc, sig_len_state)) & WDEV_RX_CTRL_SIG_LEN_MASK;

        /* The Ext IV bit of the security header's key ID byte. */
        if (rx_load8(frame + hdrlen + 3) & 32u) {
            const uint8_t *iv = data + hdrlen;
            pn_hi = (uint32_t)rx_load8(iv + 7) << 8;
            pn_hi |= rx_load8(iv + 6);
            pn_lo = (uint32_t)rx_load8(iv + 4) << 16;
            pn_lo |= (uint32_t)rx_load8(iv + 5) << 24;

            if (alg == PP_CIPHER_TKIP) {
                hdrlen = (uint16_t)(hdrlen + 8u);
                pn_lo |= rx_load8(iv + 2);
                pn_lo |= (uint32_t)rx_load8(iv) << 8;
                payload_len = (uint16_t)(len - 8u - hdrlen);
            } else if (alg == PP_CIPHER_GCMP) {
                hdrlen = (uint16_t)(hdrlen + 8u);
                pn_lo |= rx_load8(iv);
                pn_lo |= (uint32_t)rx_load8(iv + 1) << 8;
                payload_len = (uint16_t)(len - 20u - hdrlen);
            } else if (alg == PP_CIPHER_SMS4) {
                hdrlen = (uint16_t)(hdrlen + 18u);
                pn_lo |= (uint32_t)rx_load8(iv + 3) << 8;
                pn_lo |= rx_load8(iv + 2);
                payload_len = (uint16_t)(len - 20u - hdrlen);
            } else {
                pn_lo |= rx_load8(iv);
                hdrlen = (uint16_t)(hdrlen + 8u);
                pn_lo |= (uint32_t)rx_load8(iv + 1) << 8;
                payload_len = (uint16_t)(len - 12u - hdrlen);
            }
            check_pn = 1;
        } else {
            hdrlen = (uint16_t)(hdrlen + 4u);
            payload_len = (uint16_t)(len - 8u - hdrlen);
        }
    } else {
        if (alg != PP_CIPHER_NONE) {
            reject = "reject plaintext fragment\n";
            goto log_and_drop;
        }
        payload_len = (uint16_t)((rx_load32(RX_CTRL(desc, sig_len_state)) &
                                  WDEV_RX_CTRL_SIG_LEN_MASK)
                                 - 4u - hdrlen);
    }

    saved = rx_load32(FRAG(pkt));
    if (saved == 0) {
        if (frag != 0)
            goto drop;
        goto cache;
    }

    uint8_t *saved_packet = rx_ptr(saved);
    uint8_t *saved_link = rx_ptr(rx_load32(EB(saved_packet, desc)));
    uint8_t *saved_frame = rx_ptr(rx_load32(saved_link + offsetof(struct pp_lldesc, buf)));
    uint32_t tid = pp_gettid(frame);

    if (tid != pp_gettid(saved_frame))
        goto drop;
    /* addr1 and addr2 must match. */
    if (rx_compare(WH(frame, addr1), WH(saved_frame, addr1), 12) != 0)
        goto drop;

    uint32_t saved_seq = rx_load16(WH(saved_frame, seq_ctrl));
    if ((saved_seq ^ seq) & ~(uint32_t)PP_SEQ_FRAG_MASK) {
        if (frag != 0)
            goto drop_both;
        ppRecycleRxPkt(saved);
        goto cache;
    }

    uint32_t next_seq = saved_seq + 1u;
    if (seq != next_seq) {
        if (seq <= next_seq)
            goto drop;
        goto drop_both;
    }

    if (check_pn) {
        uint32_t old_lo = rx_load32(FRAG(pn_lo));
        uint32_t old_hi = rx_load32(FRAG(pn_hi));
        uint32_t next_lo = old_lo + 1u;
        uint32_t next_hi = old_hi + (next_lo < old_lo);
        if (pn_lo != next_lo || pn_hi != next_hi)
            goto drop_both;
    }

    uint16_t used = rx_load16(FRAG(len));
    uint32_t limit = rx_load32((uint8_t *)rx_txrx + offsetof(struct pp_txrx, rx_block_size)) -
                     sizeof(struct wdev_rx_ctrl);

    if ((uint32_t)used + payload_len < limit) {
        uint8_t *saved_desc = rx_ptr(rx_load32(EB(saved_packet, data)));
        rx_copy(saved_frame + used, frame + hdrlen, payload_len);

        /* Grow sig_len and the two length fields in the reserved bits of
           words 1 (23:8) and 0 (27:16) by the appended payload. */
        used = rx_load16(FRAG(len));
        uint32_t word = rx_load32(RX_CTRL(saved_desc, sig_len_state));
        rx_store16(FRAG(len), (uint16_t)(used + payload_len));
        rx_store32(RX_CTRL(saved_desc, sig_len_state),
                   (word & ~WDEV_RX_CTRL_SIG_LEN_MASK) |
                   (((word & WDEV_RX_CTRL_SIG_LEN_MASK) + payload_len) &
                    WDEV_RX_CTRL_SIG_LEN_MASK));

        word = rx_load32(RX_CTRL(saved_desc, word1));
        rx_store32(RX_CTRL(saved_desc, word1),
                   (word & UINT32_C(0xff0000ff)) |
                   ((uint32_t)(uint16_t)((word >> 8) + payload_len) << 8));

        word = rx_load32(RX_CTRL(saved_desc, word0));
        rx_store32(RX_CTRL(saved_desc, word0),
                   (word & UINT32_C(0xf000ffff)) |
                   (((((word >> 16) & 0xfffu) + payload_len) & 0xfffu) << 16));

        rx_store16(WH(saved_frame, seq_ctrl), seq);
        rx_store32(FRAG(pn_lo), pn_lo);
        rx_store32(FRAG(pn_hi), pn_hi);
    }

    ppRecycleRxPkt(pkt);
    if (more)
        return 0;

    uint8_t saved_fc1 = rx_load8(WH(saved_frame, fc1));
    uint32_t result = rx_load32(FRAG(pkt));
    rx_store8(WH(saved_frame, fc1), (uint8_t)(saved_fc1 & ~PP_FC1_MORE_FRAG));
    rx_store16(WH(saved_frame, seq_ctrl), (uint16_t)(seq & ~PP_SEQ_FRAG_MASK));

    if (alg == PP_CIPHER_TKIP) {
        _Alignas(4) uint8_t received_mic[8];
        _Alignas(4) uint8_t computed_mic[8] = {0};
        _Alignas(4) uint8_t key[32];

        uint8_t *result_link = rx_ptr(rx_load32(EB(rx_ptr(result), desc)));
        uint16_t mic_offset = (uint16_t)(rx_load16(FRAG(len)) - 8u);
        uint8_t *result_frame = rx_ptr(rx_load32(result_link + offsetof(struct pp_lldesc, buf)));

        rx_copy(received_mic, result_frame + mic_offset, 8);
        if (!ic_obtain_key(ifidx, PP_CIPHER_TKIP, 0, WH(result_frame, addr2), key, 32))
            goto drop_saved;

        ppCalTkipMic(key, result, hdrlen, computed_mic);
        if (rx_compare(computed_mic, received_mic, 8) != 0) {
            void (*cb)(uint32_t) =
                (void (*)(uint32_t))s_michael_mic_failure_cb;
            if (cb != 0 && ifidx == 0)
                cb(1);
            goto drop_saved;
        }
    }

    rx_clear_fragment();
    return result;

cache:
    rx_store32(FRAG(pkt), pkt);
    rx_store16(FRAG(len), (uint16_t)(hdrlen + payload_len));
    rx_store32(FRAG(pn_lo), pn_lo);
    rx_store32(FRAG(pn_hi), pn_hi);
    return 0;

log_and_drop:
    wifi_log(6, 32, 2, reject);
drop:
    ppRecycleRxPkt(pkt);
    return 0;

drop_both:
    ppRecycleRxPkt(pkt);
drop_saved:
    saved = rx_load32(FRAG(pkt));
    if (saved != 0)
        ppRecycleRxPkt(saved);
    rx_clear_fragment();
    return 0;
}
