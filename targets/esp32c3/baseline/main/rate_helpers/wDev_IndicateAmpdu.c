/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/esf_buf.h"
#include "pp/wdev.h"

extern uint32_t wdev_csi_len_align(void *);
extern void wdev_csi_rx_process(void *, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t);
extern int wDev_RxSecError(uint32_t);
extern uint32_t roundup2(uint32_t, uint32_t);
extern void *esf_buf_alloc(uint32_t, uint32_t, uint32_t);
extern void esf_buf_recycle(void *);
extern void lmacRxDone(void *);

/*
 * Use the call signatures at this RV32 call site: the discard tail call
 * forwards all three incoming arguments, while the sniffer sets only a0.
 * The memcpy alias keeps the copies as external calls.
 */
extern void ampdu_discard(void *, uint32_t, uint32_t)
    __asm__("wDev_DiscardFrame");
extern void ampdu_sniff(void *) __asm__("wDev_SnifferRxAmpdu");
extern void *ampdu_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint32_t ampdu_u32 __attribute__((__may_alias__));
typedef uint16_t ampdu_u16 __attribute__((__may_alias__));

static inline uint32_t load32(const void *p)
{
    return *(const volatile ampdu_u32 *)p;
}

static inline uint16_t load16(const void *p)
{
    return *(const volatile ampdu_u16 *)p;
}

static inline uint8_t load8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline void store32(void *p, uint32_t value)
{
    *(volatile ampdu_u32 *)p = value;
}

static inline void store8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline uint8_t *load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

#define LLD(p, field) ((p) + offsetof(struct pp_lldesc, field))
#define EB(p, field) ((p) + offsetof(struct esf_buf, field))
#define RX_INFO(p, field) ((p) + offsetof(struct wdev_rx_info, field))

/* The RX buffer starts with the 44 bytes of wifi_pkt_rx_ctrl_t ahead of
   its last word (and any CSI); each A-MPDU subframe follows as that last
   word (sig_len, rx_state) and the frame. */
#define RX_CTRL_HEAD offsetof(struct wdev_rx_ctrl, sig_len_state)
#define SUB_CTRL_LEN (sizeof(struct wdev_rx_ctrl) - RX_CTRL_HEAD)
#define SUB_STATE_BYTE 3u /* rx_state, the top byte */
/* Frame control as a little-endian halfword: fc1's Protected Frame bit. */
#define FC_PROTECTED 0x4000u

static inline uint32_t desc_length(const uint8_t *desc)
{
    return (load32(LLD(desc, ctrl)) >> PP_LLDESC_LENGTH_SHIFT) & 0xfffu;
}

static inline uint32_t desc_last(const uint8_t *desc)
{
    return (load32(LLD(desc, ctrl)) >> 30) & 1u; /* PP_LLDESC_EOF_MASK */
}

void wDev_IndicateAmpdu(void *frame, uint32_t arg1, uint32_t arg2)
{
    uint8_t *desc = load_ptr(&wDevCtrl.rx_head);
    uint8_t *first_data = load_ptr(LLD(desc, buf));
    uint32_t csi_len = (uint16_t)wdev_csi_len_align(first_data);
    uint32_t offset = RX_CTRL_HEAD + csi_len;
    int csi_pending = 1;

    for (;;) {
        if (desc_last(desc)) {
            if (!desc_last(desc) || offset + 24u >= desc_length(desc))
                goto reread_and_discard;
        }

        uint8_t *subheader = load_ptr(LLD(desc, buf)) + offset;
        uint32_t raw_len = load32(subheader) & WDEV_RX_CTRL_SIG_LEN_MASK;
        if (((raw_len - 24u) & 0xfffu) > 1575u)
            goto discard;

        /* The subframe's frame control, possibly in the next block. */
        uint32_t payload_offset = offset + SUB_CTRL_LEN;
        uint16_t flags;
        if (payload_offset < desc_length(desc)) {
            flags = load16(subheader + SUB_CTRL_LEN);
        } else {
            uint8_t *next = load_ptr(LLD(desc, next));
            flags = load16(load_ptr(LLD(next, buf)));
        }

        uint32_t length = raw_len;
        if ((flags & FC_PROTECTED) && (load32(first_data) & WDEV_RX_CTRL_MATCH_MASK))
            length -= 8u;

        uint32_t status = load8(subheader + SUB_STATE_BYTE);
        if (status != 0u && status != 198u && !wDev_RxSecError(status)) {
            uint32_t end = offset + length;
            if (end >= desc_length(desc)) {
                if (desc_last(desc))
                    goto reread_and_discard;
                uint32_t span = desc_length(desc);
                desc = load_ptr(LLD(desc, next));
                end -= span;
            }
            offset = roundup2(end, 4u);
            continue;
        }

        /* A new RX buffer: the shared rx_ctrl head, this subframe's last
           word, then its frame. */
        uint8_t *buf = esf_buf_alloc(0u, ESF_BUF_TYPE_RX_DATA,
                                     (raw_len + sizeof(struct wdev_rx_ctrl)) & 0xfffu);
        if (!buf)
            goto discard;

        ampdu_copy(load_ptr(LLD(load_ptr(EB(buf, desc)), buf)), first_data, RX_CTRL_HEAD);
        ampdu_copy(load_ptr(LLD(load_ptr(EB(buf, desc)), buf)) + RX_CTRL_HEAD, subheader,
                   SUB_CTRL_LEN);

        uint32_t span = desc_length(desc);
        uint8_t *src = load_ptr(LLD(desc, buf));
        uint8_t *out_desc = load_ptr(EB(buf, desc));
        uint32_t last;

        if (offset + length < span) {
            ampdu_copy(load_ptr(LLD(out_desc, buf)) + sizeof(struct wdev_rx_ctrl),
                       src + payload_offset, length - SUB_CTRL_LEN);
            offset += roundup2(length, 4u);
            last = 0;
        } else {
            span = desc_length(desc);
            uint32_t here = span - offset;
            offset = length - here;
            ampdu_copy(load_ptr(LLD(out_desc, buf)) + sizeof(struct wdev_rx_ctrl),
                       src + payload_offset, here - SUB_CTRL_LEN);

            last = desc_last(desc);
            if (last) {
                if (offset != 0u) {
                    esf_buf_recycle(buf);
                    goto reread_and_discard;
                }
            } else {
                desc = load_ptr(LLD(desc, next));
                if (offset != 0u) {
                    uint8_t *tail_desc = load_ptr(EB(buf, desc));
                    uint8_t *tail_src = load_ptr(LLD(desc, buf));
                    ampdu_copy(load_ptr(LLD(tail_desc, buf)) + here + RX_CTRL_HEAD,
                               tail_src, offset);
                    offset = roundup2(offset, 4u);
                }
            }
        }

        if (csi_len != 0u && csi_pending) {
            uint8_t *head = load_ptr(&wDevCtrl.rx_head);
            uint32_t addr = load32(EB(buf, data));
            wdev_csi_rx_process(load_ptr(LLD(head, buf)) + RX_CTRL_HEAD, csi_len,
                                addr, addr + sizeof(struct wdev_rx_ctrl),
                                (uint16_t)length, 0u);
            csi_pending = 0;
        }

        /* arg2 goes in the receive-time slot, as wDev_IndicateFrame()'s tag. */
        uint8_t *meta = load_ptr(EB(buf, txdesc));
        store32(RX_INFO(meta, timestamp), arg2);
        store8(RX_INFO(meta, channel), load8(&wDevCtrl.channel));
        store8(RX_INFO(meta, second_channel), load8(&wDevCtrl.second_channel));
        store32(RX_INFO(meta, flags), load32(RX_INFO(meta, flags)) | WDEV_RX_INFO_AMPDU);

        if (load8(&wDevCtrl.promis) == 1u &&
            (load32(first_data) & 0x80000000u))
            ampdu_sniff(buf);

        if (load32(first_data) & WDEV_RX_CTRL_MATCH_MASK)
            lmacRxDone(buf);
        else
            esf_buf_recycle(buf);

        if (last)
            goto reread_and_discard;
    }

reread_and_discard:
    (void)load32(desc);
discard:
    ampdu_discard(frame, arg1, arg2);
}
