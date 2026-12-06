/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "pp/lmac.h"
#include "pp/pp.h"

/* lmacConfMib under a local name, keeping this body's byte view. */
extern uint8_t frag_conf_mib[64] __asm__("lmacConfMib");

extern uint32_t pp_hdrsize(const void *);
extern uint32_t roundup2(uint32_t, uint32_t);
extern void ppAssembleMicHdr(const void *, void *);
extern int ic_get_key(void *, void *, void *, void *, uint32_t, void *, uint32_t);
extern uint32_t getle32(const void *);
extern void putle32(void *, uint32_t);
extern uint32_t xswap(uint32_t);
extern void *esf_buf_alloc(uint32_t, uint32_t, uint32_t);
extern void esf_buf_recycle(void *);
extern void rcGetSched(void *, void *);

/* Keep the calls to the external memcpy symbol, including fixed-size copies. */
extern void *pp_copy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t pp_u16 __attribute__((__may_alias__));
typedef uint32_t pp_u32 __attribute__((__may_alias__));

static inline uint32_t addr(const void *p)
{
    return (uint32_t)(uintptr_t)p;
}

static inline void *ptr(uint32_t a)
{
    return (void *)(uintptr_t)a;
}

static inline uint8_t rd8(uint32_t a)
{
    return *(volatile uint8_t *)ptr(a);
}

static inline uint16_t rd16(uint32_t a)
{
    return *(volatile pp_u16 *)ptr(a);
}

static inline uint32_t rd32(uint32_t a)
{
    return *(volatile pp_u32 *)ptr(a);
}

static inline void wr8(uint32_t a, uint8_t v)
{
    *(volatile uint8_t *)ptr(a) = v;
}

static inline void wr16(uint32_t a, uint16_t v)
{
    *(volatile pp_u16 *)ptr(a) = v;
}

static inline void wr32(uint32_t a, uint32_t v)
{
    *(volatile pp_u32 *)ptr(a) = v;
}

#define EB(p, field) ((p) + offsetof(struct esf_buf, field))
#define TXD(p, field) ((p) + offsetof(struct esf_txdesc, field))
#define LLD(p, field) ((p) + offsetof(struct pp_lldesc, field))
#define WH(p, field) ((p) + offsetof(struct net80211_frame, field))

/* The cipher in TX descriptor word 4, still shifted (PP_TXDESC_CIPHER()). */
static inline uint32_t cipher_bits(uint32_t ctrl)
{
    return rd32(TXD(ctrl, word4)) & PP_TXDESC_CIPHER_MASK;
}

/* Hand the data descriptor to the hardware as one complete block. */
static void set_buffer_length(uint32_t desc, uint32_t length)
{
    wr32(desc, rd32(desc) | PP_LLDESC_OWNER_MASK);
    wr32(desc, rd32(desc) | PP_LLDESC_EOF_MASK);
    wr32(desc, rd32(desc) & ~PP_LLDESC_SOSF_MASK);
    wr32(desc, (rd32(desc) & ~PP_LLDESC_LENGTH_MASK) |
               ((length & 0xfffu) << PP_LLDESC_LENGTH_SHIFT));
}

static void advance_iv(uint32_t iv, uint32_t cipher, uint8_t increment)
{
    uint32_t low, high, next;

    if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_CCMP) ||
        cipher == PP_TXDESC_CIPHER(PP_CIPHER_GCMP)) {
        low = (uint32_t)rd8(iv)
            | ((uint32_t)rd8(iv + 1) << 8)
            | ((uint32_t)rd8(iv + 4) << 16)
            | ((uint32_t)rd8(iv + 5) << 24);
        high = (uint32_t)rd8(iv + 6) | ((uint32_t)rd8(iv + 7) << 8);
        next = low + increment;
        high += next < low;
        wr8(iv, (uint8_t)next);
        wr8(iv + 1, (uint8_t)(next >> 8));
        wr8(iv + 6, (uint8_t)high);
        wr8(iv + 4, (uint8_t)(next >> 16));
        wr8(iv + 5, (uint8_t)(next >> 24));
        wr8(iv + 7, (uint8_t)(high >> 8));
    } else if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_TKIP)) {
        low = (uint32_t)rd8(iv + 2)
            | ((uint32_t)rd8(iv) << 8)
            | ((uint32_t)rd8(iv + 4) << 16)
            | ((uint32_t)rd8(iv + 5) << 24);
        high = (uint32_t)rd8(iv + 6) | ((uint32_t)rd8(iv + 7) << 8);
        next = low + increment;
        high += next < low;
        wr8(iv, (uint8_t)(next >> 8));
        wr8(iv + 1, (uint8_t)(((next >> 8) & 0x7fu) | 0x20u));
        wr8(iv + 2, (uint8_t)next);
        wr8(iv + 4, (uint8_t)(next >> 16));
        wr8(iv + 5, (uint8_t)(next >> 24));
        wr8(iv + 6, (uint8_t)high);
        wr8(iv + 7, (uint8_t)(high >> 8));
    } else if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_SMS4)) {
        low = (uint32_t)rd8(iv + 2)
            | ((uint32_t)rd8(iv + 3) << 8)
            | ((uint32_t)rd8(iv + 4) << 16)
            | ((uint32_t)rd8(iv + 5) << 24);
        high = (uint32_t)rd8(iv + 6) | ((uint32_t)rd8(iv + 7) << 8);
        next = low + increment;
        high += next < low;
        wr8(iv + 2, (uint8_t)next);
        wr8(iv + 3, (uint8_t)(next >> 8));
        wr8(iv + 4, (uint8_t)(next >> 16));
        wr8(iv + 5, (uint8_t)(next >> 24));
        wr8(iv + 6, (uint8_t)high);
        wr8(iv + 7, (uint8_t)(high >> 8));
    }
}

/* Copy the first fragment's TX descriptor state into a new fragment's:
   word 4's key byte, cipher, queue (bits 23:20), bits 15:12 and bit 16;
   word 0 (plus ESF_TXDESC_FRAGMENT); the rate; the timestamp; and word 1's
   access category (bits 7:4) and TID (bits 3:0) nibbles. */
static void set_fragment_control(uint32_t src, uint32_t dst)
{
    uint8_t key_info = rd8(TXD(src, word4));
    uint32_t flags = rd32(TXD(dst, word0)) | ESF_TXDESC_FRAGMENT;
    uint32_t bits, word;

    wr8(TXD(dst, word4), key_info);
    bits = rd32(TXD(src, word4)) & PP_TXDESC_CIPHER_MASK;
    word = (rd32(TXD(dst, word4)) & ~PP_TXDESC_CIPHER_MASK) | bits;
    wr32(TXD(dst, word4), word);
    wr32(TXD(dst, word0), flags);
    wr32(TXD(dst, word0), rd32(TXD(src, word0)) | flags);
    wr8(TXD(dst, rate), rd8(TXD(src, rate)));
    wr32(TXD(dst, timestamp), rd32(TXD(src, timestamp)));

    word = (word & 0xff0fffffu) | (rd32(TXD(src, word4)) & 0x00f00000u);
    wr32(TXD(dst, word4), word);

    bits = rd32(TXD(src, word1)) & 0xf0u;
    flags = (rd32(TXD(dst, word1)) & 0xffffff0fu) | bits;
    wr32(TXD(dst, word1), flags);
    flags = (flags & 0xfffffff0u) | (rd32(TXD(src, word1)) & 0x0fu);
    wr32(TXD(dst, word1), flags);

    word = (word & 0xffff0fffu) | (rd32(TXD(src, word4)) & 0xf000u);
    wr32(TXD(dst, word4), word);
    word = (word & 0xfffeffffu) | ((uint32_t)(rd16(TXD(src, word4) + 2) & 1u) << 16);
    wr32(TXD(dst, word4), word);
}

uint32_t ppTxFragmentProc(uint32_t packet)
{
    struct {
        uint8_t pad0[7];
        uint8_t key_info;
        uint32_t key_out1;
        uint32_t key_out2;
        uint8_t key_out3[6];
        uint8_t pad1[2];
        uint32_t mic[2];
        uint8_t key[32];
    } _Alignas(16) scratch;

    uint32_t original_length = rd16(EB(packet, len));
    uint32_t limit, ctrl, flags, header, header_size;
    uint32_t prefix, trailer, payload_offset, remaining;
    uint32_t cipher, tail, last, last_header, fragment;
    uint16_t fragment_number;
    uint8_t iv_increment;

    scratch.mic[0] = 0;
    scratch.mic[1] = 0;

    limit = rd16(addr(frag_conf_mib) + offsetof(struct lmac_conf_mib, frag_threshold));
    if (limit == 0 || original_length / limit > 3)
        limit = 512;

    ctrl = rd32(EB(packet, txdesc));
    {
        uint32_t desc = rd32(EB(packet, desc));
        flags = rd32(TXD(ctrl, word0));
        header = rd32(LLD(desc, buf));
    }
    if (flags & ESF_TXDESC_PREFIXED)
        header += 8;
    header_size = pp_hdrsize(ptr(header));

    /* Security header and trailer (with the FCS) lengths per cipher. */
    switch (cipher_bits(ctrl)) {
    case PP_TXDESC_CIPHER(PP_CIPHER_NONE): prefix = 0;  trailer = 4;  break;
    case PP_TXDESC_CIPHER(PP_CIPHER_WEP):  prefix = 4;  trailer = 8;  break;
    case PP_TXDESC_CIPHER(PP_CIPHER_TKIP): prefix = 8;  trailer = 16; break;
    case PP_TXDESC_CIPHER(PP_CIPHER_CCMP): prefix = 8;  trailer = 12; break;
    case PP_TXDESC_CIPHER(PP_CIPHER_SMS4): prefix = 18; trailer = 20; break;
    case PP_TXDESC_CIPHER(PP_CIPHER_GCMP): prefix = 8;  trailer = 20; break;
    default: goto rollback;
    }

    wr8(WH(header, fc1), rd8(WH(header, fc1)) | PP_FC1_MORE_FRAG);
    wr32(TXD(ctrl, word0), flags | ESF_TXDESC_FRAGMENT);

    tail = packet;
    last = 0;
    payload_offset = limit + header_size + prefix;
    remaining = (uint32_t)rd16(EB(packet, hdr_len)) + original_length
              - trailer - payload_offset;

    for (;;) {
        uint32_t chunk, allocation_length, src_desc, dst_desc;

        cipher = cipher_bits(rd32(EB(packet, txdesc)));
        if ((int32_t)remaining <= 0)
            break;

        /* The last fragment of a TKIP frame also carries the 8-byte MIC. */
        chunk = remaining < limit ? remaining : limit;
        allocation_length = chunk + prefix;
        if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_TKIP) && remaining <= limit)
            allocation_length += 8;

        last = addr(esf_buf_alloc(0, ESF_BUF_TYPE_TX_FG, allocation_length));
        if (last == 0)
            goto rollback;

        dst_desc = rd32(EB(last, desc));
        remaining -= chunk;
        src_desc = rd32(EB(packet, desc));
        pp_copy(ptr(rd32(LLD(dst_desc, buf)) + prefix),
                ptr(rd32(LLD(src_desc, buf)) + payload_offset), chunk);

        wr32(EB(tail, free_next), last);
        wr32(EB(last, free_next), 0);
        payload_offset += chunk;
        tail = last;
    }

    /* TKIP: the Michael MIC over the whole MSDU (ppCalTkipMic's loop). */
    if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_TKIP)) {
        uint32_t payload_length = rd16(EB(packet, hdr_len));
        uint32_t padded_length, pad_count, left, right;
        uint8_t i;

        payload_length += rd16(EB(packet, len));
        scratch.key_info = 0;
        scratch.key_out1 = 0;
        scratch.key_out2 = 0;
        for (i = 0; i < sizeof scratch.key_out3; ++i)
            scratch.key_out3[i] = 0;

        payload_length -= header_size + prefix + trailer;
        padded_length = roundup2(payload_length + 21, 4);
        pad_count = padded_length - (payload_length + 16) - 1;

        _Alignas(16) uint8_t message[(padded_length + 15u) & ~15u];

        ppAssembleMicHdr(ptr(header), message);
        pp_copy(message + 16, ptr(header + header_size + prefix), payload_length);
        message[16 + payload_length] = 0x5a;
        for (i = 0; i < pad_count; ++i)
            message[17 + payload_length + i] = 0;

        ctrl = rd32(EB(packet, txdesc));
        if (ic_get_key(&scratch.key_info, &scratch.key_out1, &scratch.key_out2,
                       scratch.key_out3, rd8(TXD(ctrl, word4)) & 0xbfu,
                       scratch.key, 32) != 0)
            goto rollback;

        left = getle32(scratch.key + 24);
        right = getle32(scratch.key + 28);
        for (uint32_t off = 0; off < padded_length; off += 4) {
            left ^= getle32(message + off);
            right ^= (left << 17) | (left >> 15);
            left += right;
            right ^= xswap(left);
            left += right;
            right ^= (left << 3) | (left >> 29);
            left += right;
            right ^= (left >> 2) | (left << 30);
            left += right;
        }
        putle32(&scratch.mic[0], left);
        putle32(&scratch.mic[1], right);
        trailer = (uint8_t)(trailer - 8);
    }

    fragment_number = 0;
    iv_increment = 0;
    last_header = 0;
    for (fragment = rd32(EB(packet, free_next)); fragment != 0;
         fragment = rd32(EB(fragment, free_next))) {
        uint32_t desc, frag_header, frag_ctrl, trc, second_desc, word, length;
        uint16_t frag_length, header_length;

        /* Copy the security header and advance its packet number. */
        if (prefix != 0) {
            uint32_t src_desc = rd32(EB(packet, desc));
            desc = rd32(EB(fragment, desc));
            pp_copy(ptr(rd32(LLD(desc, buf))), ptr(rd32(LLD(src_desc, buf)) + header_size),
                    prefix);

            cipher = cipher_bits(rd32(EB(packet, txdesc)));
            desc = rd32(EB(fragment, desc));
            if (cipher == PP_TXDESC_CIPHER(PP_CIPHER_TKIP) ||
                cipher == PP_TXDESC_CIPHER(PP_CIPHER_CCMP) ||
                cipher == PP_TXDESC_CIPHER(PP_CIPHER_SMS4) ||
                cipher == PP_TXDESC_CIPHER(PP_CIPHER_GCMP)) {
                uint32_t iv = rd32(LLD(desc, buf));
                ++iv_increment;
                advance_iv(iv, cipher, iv_increment);
            }
        }

        /* Prepend a copy of the 802.11 header with the fragment number. */
        desc = rd32(EB(fragment, desc));
        frag_header = rd32(LLD(desc, buf)) - header_size;
        wr32(LLD(desc, buf), frag_header);
        if (rd32(TXD(rd32(EB(fragment, txdesc)), word0)) & ESF_TXDESC_PREFIXED)
            frag_header += 8;
        pp_copy(ptr(frag_header), ptr(header), header_size);

        ctrl = rd32(EB(packet, txdesc));
        wr16(EB(fragment, hdr_len), (uint16_t)header_size);
        ++fragment_number;
        wr16(WH(frag_header, seq_ctrl),
             rd16(WH(frag_header, seq_ctrl)) | (fragment_number & PP_SEQ_FRAG_MASK));

        frag_ctrl = rd32(EB(fragment, txdesc));
        set_fragment_control(ctrl, frag_ctrl);
        last = fragment;
        last_header = frag_header;

        trc = rd32(EB(packet, trc));
        wr32(EB(fragment, trc), trc);
        rcGetSched(ptr(trc), ptr(frag_ctrl));

        second_desc = rd32(EB(fragment, desc_last));
        wr32(second_desc, rd32(second_desc) | PP_LLDESC_EOF_MASK);
        length = (rd32(second_desc) >> PP_LLDESC_LENGTH_SHIFT) & 0xfffu;
        word = rd32(second_desc);
        wr32(second_desc, (word & ~PP_LLDESC_LENGTH_MASK)
                         | (((length + trailer) & 0xfffu) << PP_LLDESC_LENGTH_SHIFT));

        frag_length = (uint16_t)(rd16(EB(fragment, len)) + trailer);
        desc = rd32(EB(fragment, desc));
        header_length = rd16(EB(fragment, hdr_len));
        wr16(EB(fragment, len), frag_length);
        set_buffer_length(desc, (uint32_t)frag_length + header_length);
    }

    {
        uint32_t desc = rd32(EB(packet, desc));
        uint16_t header_length = rd16(EB(packet, hdr_len));
        uint16_t first_length = (uint16_t)(limit + prefix + trailer);
        wr16(EB(packet, len), first_length);
        set_buffer_length(desc, (uint32_t)first_length + header_length);
    }

    if (last == 0 || last_header == 0)
        goto rollback;

    wr8(WH(last_header, fc1), rd8(WH(last_header, fc1)) & (uint8_t)~PP_FC1_MORE_FRAG);
    ctrl = rd32(EB(last, txdesc));
    wr32(TXD(ctrl, word0), rd32(TXD(ctrl, word0)) | ESF_TXDESC_FRAGMENT_MASK);
    ctrl = rd32(EB(packet, txdesc));
    wr32(EB(last, free_next), 0);

    if (cipher_bits(ctrl) == PP_TXDESC_CIPHER(PP_CIPHER_TKIP)) {
        uint32_t desc = rd32(EB(last, desc));
        uint32_t length = rd16(EB(last, len));
        length += rd16(EB(last, hdr_len));
        pp_copy(ptr(rd32(LLD(desc, buf)) + length - trailer - 8), scratch.mic, 8);
    }
    return (uint16_t)(fragment_number + 1u);

rollback:
    fragment = rd32(EB(packet, free_next));
    while (fragment != 0) {
        uint32_t next = rd32(EB(fragment, free_next));
        wr32(EB(fragment, free_next), 0);
        esf_buf_recycle(ptr(fragment));
        fragment = next;
    }

    wr8(WH(header, fc1), rd8(WH(header, fc1)) & (uint8_t)~PP_FC1_MORE_FRAG);
    ctrl = rd32(EB(packet, txdesc));
    wr32(TXD(ctrl, word0), rd32(TXD(ctrl, word0)) & ~ESF_TXDESC_FRAGMENT);
    {
        uint16_t header_length = rd16(EB(packet, hdr_len));
        wr32(EB(packet, free_next), 0);
        wr16(EB(packet, len), (uint16_t)original_length);
        set_buffer_length(rd32(EB(packet, desc)), original_length + header_length);
    }
    return 0;
}
