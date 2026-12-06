/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "net80211/osi_funcs.h"
#include "pp/esf_buf.h"
#include "pp/lmac.h"

/* g_osi_funcs_p and g_lmac_cnt under local names, keeping this body's
   slot-table and byte views. */
extern void **eb_osi_funcs __asm__("g_osi_funcs_p");
extern void *g_wifi_global_lock;
extern uint8_t eb_lmac_cnt[sizeof(struct lmac_cnt)] __asm__("g_lmac_cnt");

#define OSI_SLOT(field) (offsetof(struct wifi_osi_funcs, field) / sizeof(void *))
#define LIST(field) offsetof(struct esf_buf_list_desc, field)
#define CNT(field) offsetof(struct lmac_eb_cnt, field)

/* A dynamic buffer: 96 bytes of header ahead of the data block. */
struct esf_buf_dynamic {
    struct esf_buf eb;
    struct pp_lldesc desc;
    struct esf_txdesc txdesc;
};

#define DYN(field) offsetof(struct esf_buf_dynamic, field)
#define EB(field) offsetof(struct esf_buf, field)

_Static_assert(DYN(desc) == 48, "data descriptor at +48");
_Static_assert(DYN(txdesc) == 60, "TX descriptor at +60");
_Static_assert(sizeof(struct esf_buf_dynamic) == 96, "96-byte header");
extern void *esf_buf_alloc_dynamic_default_handler(uint32_t);

typedef void (*lock_fn)(void *);
typedef void *(*alloc_fn)(size_t);

/* The byte helpers are forced inline: GCC 15 -Os kept them out of line (15 calls per
 * allocation; evidence/tx-residual-02), while retail uses inline lw/sw. */

static inline __attribute__((always_inline)) uint16_t load16le(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static inline __attribute__((always_inline)) uint32_t load32le(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static inline __attribute__((always_inline)) void store16le(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
}

static inline __attribute__((always_inline)) void store32le(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

void *esf_buf_alloc_dynamic(void *desc, uint32_t len, const void *src)
{
    uint8_t *d = desc;
    const uint16_t initial_limit = load16le(d + LIST(max));
    const uint32_t type = d[LIST(type)];
    const uint32_t headroom = d[LIST(headroom)];
    uint8_t *buf;

    if (initial_limit != 0) {
        ((lock_fn)eb_osi_funcs[OSI_SLOT(_mutex_lock)])(g_wifi_global_lock);
        uint16_t used = load16le(d + LIST(alloc));
        uint16_t limit = load16le(d + LIST(max));
        uint8_t *cnt = eb_lmac_cnt + sizeof(struct lmac_eb_cnt) * type;
        if (used >= limit) {
            store16le(cnt + CNT(fail_fc), (uint16_t)(load16le(cnt + CNT(fail_fc)) + 1u));
            ((lock_fn)eb_osi_funcs[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);
            return NULL;
        }
        store16le(d + LIST(alloc), (uint16_t)(used + 1u));
        store32le(cnt + CNT(total_alloc), load32le(cnt + CNT(total_alloc)) + 1u);
        ((lock_fn)eb_osi_funcs[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);
    }

    /* TX pools come from internal memory, RX and cache pools from the
       Wi-Fi heap; 4 bytes past the data hold the canary. */
    if ((type >= ESF_BUF_TYPE_TX && type <= 4u) || type == ESF_BUF_TYPE_TX_FG) {
        buf = ((alloc_fn)eb_osi_funcs[OSI_SLOT(_malloc_internal)])(
            (size_t)(len + sizeof(struct esf_buf_dynamic) + 4u + headroom));
    } else if (type >= ESF_BUF_TYPE_RX_DATA && type <= ESF_BUF_TYPE_TX_CACHE) {
        buf = ((alloc_fn)eb_osi_funcs[OSI_SLOT(_wifi_malloc)])(
            (size_t)(len + sizeof(struct esf_buf_dynamic) + 4u + headroom));
    } else {
        buf = esf_buf_alloc_dynamic_default_handler(type);
    }

    if (buf == NULL) {
        if (load16le(d + LIST(max)) != 0) {
            ((lock_fn)eb_osi_funcs[OSI_SLOT(_mutex_lock)])(g_wifi_global_lock);
            uint16_t used = load16le(d + LIST(alloc));
            uint8_t *cnt = eb_lmac_cnt + sizeof(struct lmac_eb_cnt) * type;
            if (used != 0) {
                store16le(d + LIST(alloc), (uint16_t)(used - 1u));
                store32le(cnt + CNT(total_alloc), load32le(cnt + CNT(total_alloc)) + 1u);
            }
            store16le(cnt + CNT(fail_oom), (uint16_t)(load16le(cnt + CNT(fail_oom)) + 1u));
            ((lock_fn)eb_osi_funcs[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);
        }
        return NULL;
    }

    /* Keep the explicit library calls, including the zero-headroom call. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    clear(buf, 0, sizeof(struct esf_buf_dynamic));
    uint8_t *data = buf + sizeof(struct esf_buf_dynamic);
    uint8_t *meta = buf + DYN(desc);
    store32le(buf + EB(txdesc), (uint32_t)(uintptr_t)(buf + DYN(txdesc)));
    store32le(buf + EB(data), (uint32_t)(uintptr_t)data);
    store32le(buf + EB(desc), (uint32_t)(uintptr_t)meta);
    clear(data, 0, headroom);
    store16le(buf + EB(desc_count), 1);
    uint32_t desc_word = load32le(d + LIST(txdesc_init));
    uint8_t *payload = data + headroom;
    store32le(buf + DYN(txdesc.word0), desc_word);
    uint32_t flags = load32le(buf + DYN(txdesc.word1));
    store32le(buf + EB(desc_last), (uint32_t)(uintptr_t)meta);
    store32le(buf + DYN(txdesc.word1), flags | 15u);
    store32le(buf + DYN(desc.buf), (uint32_t)(uintptr_t)payload);

    uint32_t span = headroom + len;
    uint32_t size_field;
    if (span <= 0xffbu) {
        store32le(data + span, UINT32_C(0xdeadbeef));
        size_field = (headroom + (uint16_t)len) & PP_LLDESC_SIZE_MASK;
    } else {
        size_field = 0xffcu;
    }
    store32le(meta + offsetof(struct pp_lldesc, ctrl),
              (load32le(meta + offsetof(struct pp_lldesc, ctrl)) & ~PP_LLDESC_SIZE_MASK) |
              size_field);
    store16le(buf + EB(len), (uint16_t)len);
    buf[EB(type)] = (uint8_t)type;

    if (src != NULL) {
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(payload, src, len);
    }

    return buf;
}
