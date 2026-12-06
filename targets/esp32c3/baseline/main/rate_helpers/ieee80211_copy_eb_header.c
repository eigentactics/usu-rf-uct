/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "pp/esf_buf.h"
#include "pp/pp.h"

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/* Use a separate C name so the two calls are not expanded as builtins. */
extern void *eb_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint16_t load16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static uint32_t load32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static void store32(uint8_t *p, uint32_t value)
{
    *(alias_u32 *)p = value;
}

static uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

#define EBUF_FIELD(p, member) \
    ((uint8_t *)(p) + offsetof(struct net80211_ebuf, member))

void ieee80211_copy_eb_header(uint8_t *dst, uint8_t *src)
{
    uint8_t *src_desc = load_ptr(EBUF_FIELD(src, txdesc));
    uint32_t src_bit =
        load32(src_desc + offsetof(struct net80211_txdesc, control)) &
        PP_TXDESC_IFX_MASK;
    uint8_t *dst_desc = load_ptr(EBUF_FIELD(dst, txdesc));

    store32(dst_desc + offsetof(struct net80211_txdesc, control),
            (load32(dst_desc + offsetof(struct net80211_txdesc, control)) &
             ~PP_TXDESC_IFX_MASK) | src_bit);

    src_bit = ((uint32_t)load16(EBUF_FIELD(src, flags) + 2) &
               UINT32_C(1)) << 16;
    store32(EBUF_FIELD(dst, flags),
            (load32(EBUF_FIELD(dst, flags)) &
             UINT32_C(0xfffeffff)) | src_bit);

    if ((load32(src_desc + offsetof(struct net80211_txdesc, flags)) &
         ESF_TXDESC_RAW) != 0) {
        eb_memcpy(load_ptr(EBUF_FIELD(dst, desc)),
                  load_ptr(EBUF_FIELD(src, desc)), 4);
        eb_memcpy(load_ptr(EBUF_FIELD(dst, txdesc)),
                  load_ptr(EBUF_FIELD(src, txdesc)),
                  sizeof(struct net80211_txdesc));

        store16(EBUF_FIELD(dst, hdr_len), load16(EBUF_FIELD(src, hdr_len)));
        store16(EBUF_FIELD(dst, len), load16(EBUF_FIELD(src, len)));
        store32(EBUF_FIELD(dst, trc), load32(EBUF_FIELD(src, trc)));
    }
}
