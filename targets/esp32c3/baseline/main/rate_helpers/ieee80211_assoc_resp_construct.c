/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/ht.h"
#include "net80211/output.h"
#include "net80211/vap.h"

#define IC_BYTES ((const uint8_t *)&g_ic)

/* The object code reads a word at the first symbol and table entries
   directly at the second symbol, without a pointer indirection. */
extern const uint8_t mesh_ps_storage[4] __asm__("g_mesh_init_ps_type");
extern const uint8_t mesh_quick_table[] __asm__("esp_mesh_quick_funcs");

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern uint16_t ieee80211_getcapinfo(void *);
extern uint8_t *ieee80211_add_rates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_xrates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_htcap(uint8_t *, void *);
extern uint8_t *ieee80211_add_htinfo(uint8_t *, void *);
extern uint8_t *ieee80211_add_bss_max_idle(uint8_t *, void *);
extern uint8_t *ieee80211_add_extcap(uint8_t *, void *);
extern uint8_t *ieee80211_add_wme_param(uint8_t *, void *);
extern uint8_t *ieee80211_add_htcap_vendor(uint8_t *, void *);
extern uint8_t *ieee80211_add_htinfo_vendor(uint8_t *, void *);
extern uint8_t *add_appie(uint8_t *, const uint8_t *);
extern uint8_t *ieee80211_add_tie_param(uint8_t *, void *);
extern uint8_t *ieee80211_add_assoc_resp_ies(uint8_t *, void *);
extern uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *, const void *, uint32_t, uint8_t);
extern uint16_t ieee80211_vnd_lora_ie_size(uint32_t);
extern uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");
extern uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *, uint32_t);
extern uint8_t *ieee80211_vnd_ie_set(uint8_t *, uint32_t);

typedef uint8_t *(*mesh_append_fn)(uint8_t *, uint8_t *);
typedef uint8_t *(*mesh_append_ps_fn)(uint32_t, uint8_t *, uint8_t *);

static inline __attribute__((always_inline)) uint16_t load_u16(const void *p)
{
    uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t load_u32(const void *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint8_t *load_ptr(const void *p)
{
    uint8_t *value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) void store_u16(void *p, uint16_t v)
{
    uint16_t stored = v;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

struct net80211_ebuf *ieee80211_assoc_resp_construct(
    struct net80211_node *node, int status)
{
    struct net80211_vap *ctx;
    uint8_t *cursor;

    if (node == NULL ||
        (ctx = (struct net80211_vap *)load_ptr(
             (const uint8_t *)node +
             offsetof(struct net80211_node, vap))) == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 3978);
        for (;;) {
        }
    }

    uint32_t size = ieee80211_vnd_lora_ie_size(NET80211_VND_IE_TYPE_ASSOC_RESP);
    size += ieee80211_vnd_ie_size_part0(NET80211_VND_IE_TYPE_ASSOC_RESP);

    const uint8_t rate_count = ctx->rate_count;
    size += 100u + (rate_count < 8 ? (unsigned)rate_count + 8u : 16u);
    if (rate_count > 8)
        size += (unsigned)rate_count - 6u;
    if (ctx->max_idle_enable != 0)
        size += sizeof(struct net80211_bss_max_idle_ie);

    const uint8_t *app = load_ptr((const uint8_t *)&g_ic + 104); /* g_ic +0x68: unnamed IE pointer */
    if (app != NULL)
        size += load_u16(app);

    if (load_u32((const uint8_t *)&g_ic +
                 offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        size += 71u + 23u;
        if (load_u32(mesh_ps_storage) != 0)
            size += 39;
    }

    app = load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_ASSOC_RESP));
    if (app != NULL)
        size += load_u16(app);

    const uint8_t *manufacturer =
        load_ptr(IC_BYTES + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_ASSOC_RESP));
    if (manufacturer != NULL && load_u32(manufacturer + 4) != 0)
        size += (unsigned)manufacturer[8] + 10u;
    if (status == IEEE80211_STATUS_ASSOC_REJECTED_TEMP)
        size += IEEE80211_TIE_LEN;

    const uint16_t capacity = (uint16_t)size;
    struct net80211_ebuf *eb = ieee80211_getmgtframe(
        &cursor, sizeof(struct net80211_frame), capacity);
    if (eb == NULL) {
        wifi_log(1, 64, 2, "m f assoc rsp l=%d\n",
                 (unsigned)capacity);
        return NULL;
    }

    store_u16((uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len),
              sizeof(struct net80211_frame));
    const uint16_t capinfo = ieee80211_getcapinfo(node);
    uint8_t *body = cursor;
    store_u16(body + offsetof(struct net80211_assoc_resp_body, capinfo), capinfo);
    store_u16(body + offsetof(struct net80211_assoc_resp_body, status), (uint16_t)status);
    store_u16(body + offsetof(struct net80211_assoc_resp_body, assoc_id),
              status == 0
                  ? load_u16((const uint8_t *)node +
                             offsetof(struct net80211_node, associd))
                  : 0);

    const uint8_t *rates = &node->rate_count;
    uint8_t *p = ieee80211_add_rates(body + sizeof(struct net80211_assoc_resp_body), rates);
    p = ieee80211_add_xrates(p, rates);
    cursor = p;

    /* both 11b/g or 11b/g/n: an ERP element */
    if ((uint8_t)(ctx->phymode - NET80211_PHY_11BG) <= 1 &&
        (uint8_t)(node->peer_phy_mode - NET80211_PHY_11BG) <= 1) {
        p[0] = IEEE80211_ELEMID_ERP;
        p[1] = 1;
        const uint32_t flags = load_u32(IC_BYTES + offsetof(struct ieee80211com, flags));
        p[2] = (uint8_t)(((flags >> 19) & IEEE80211_ERP_USE_PROTECTION) |
                         ((flags & NET80211_IC_F_USEBARKER) != 0 ? IEEE80211_ERP_LONG_PREAMBLE : 0u));
        cursor = p + 3;
    }

    if ((load_u32((const uint8_t *)ctx +
                  offsetof(struct net80211_vap, flags_ht)) & IEEE80211_FHT_HT) != 0 &&
        (load_u32((const uint8_t *)node +
                  offsetof(struct net80211_node, flags)) &
         NET80211_NODE_F_HT) != 0) {
        cursor = ieee80211_add_htcap(cursor, node);
        cursor = ieee80211_add_htinfo(cursor, node);
    }

    if (ctx->max_idle_enable != 0) {
        const uint16_t node_idle = load_u16(
            (const uint8_t *)node +
            offsetof(struct net80211_node, max_idle_period));
        if (node_idle != 0) {
            const uint16_t ctx_idle = load_u16(
                (const uint8_t *)ctx +
                offsetof(struct net80211_vap, max_idle_period));
            store_u16((uint8_t *)node +
                          offsetof(struct net80211_node, max_idle_period),
                      node_idle < ctx_idle ? node_idle : ctx_idle);
            cursor = ieee80211_add_bss_max_idle(cursor, node);
        }
    }

    cursor = ieee80211_add_extcap(cursor, node);
    if ((load_u32((const uint8_t *)ctx +
                  offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_WME) != 0 &&
        (load_u32((const uint8_t *)node +
                  offsetof(struct net80211_node, flags)) & NET80211_NODE_F_QOS) != 0)
        cursor = ieee80211_add_wme_param(cursor, NULL);

    if ((load_u32((const uint8_t *)node +
                  offsetof(struct net80211_node, flags)) &
         (NET80211_NODE_F_HT | IEEE80211_NODE_HTCOMPAT)) ==
        (NET80211_NODE_F_HT | IEEE80211_NODE_HTCOMPAT)) {
        cursor = ieee80211_add_htcap_vendor(cursor, node);
        cursor = ieee80211_add_htinfo_vendor(cursor, node);
    }

    app = load_ptr((const uint8_t *)&g_ic + 104);
    if (app != NULL)
        cursor = add_appie(cursor, app);
    if (status == IEEE80211_STATUS_ASSOC_REJECTED_TEMP)
        cursor = ieee80211_add_tie_param(cursor, node);

    if (load_u32((const uint8_t *)&g_ic +
                 offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        _Alignas(4) uint8_t mac[6] = {0};
        mesh_append_fn append;
        wifi_get_macaddr(1, mac);

        memcpy(&append, mesh_quick_table + 60, sizeof append);
        p = append(cursor, mac);

        memcpy(&append, mesh_quick_table + 64, sizeof append);
        cursor = p;
        p = append(p, mac);

        const uint32_t ps_type = load_u32(mesh_ps_storage);
        cursor = p;
        if (ps_type != 0) {
            mesh_append_ps_fn append_ps;
            memcpy(&append_ps, mesh_quick_table + 72, sizeof append_ps);
            cursor = append_ps(16, p, mac);
        }
    }

    cursor = ieee80211_add_assoc_resp_ies(cursor, &g_ic);

    manufacturer = load_ptr(IC_BYTES + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_ASSOC_RESP));
    if (manufacturer != NULL) {
        const uint32_t value = load_u32(manufacturer + 4);
        if (value != 0) {
            cursor = ieee80211_add_ie_vendor_esp_manufacturer(
                cursor, manufacturer + 1, value, manufacturer[8]);
        }
    }

    cursor = ieee80211_vnd_lora_ie_set(cursor, NET80211_VND_IE_TYPE_ASSOC_RESP);
    p = ieee80211_vnd_ie_set(cursor, NET80211_VND_IE_TYPE_ASSOC_RESP);
    uint8_t *descriptor = load_ptr(
        (const uint8_t *)eb + offsetof(struct net80211_ebuf, desc));
    const uint16_t headroom = load_u16(
        (const uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len));
    cursor = p;
    const uintptr_t base = (uintptr_t)load_ptr(
        descriptor + offsetof(struct net80211_lldesc, buf));
    const uint16_t length = (uint16_t)((uintptr_t)p - (base + headroom));
    store_u16((uint8_t *)eb + offsetof(struct net80211_ebuf, len), length);

    if (length > capacity) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 4164);
        for (;;) {
        }
    }

    return eb;
}
