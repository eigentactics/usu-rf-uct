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
#include "net80211/chm.h"
#include "net80211/output.h"
#include "net80211/vap.h"

extern void **esp_mesh_quick_funcs;

extern void reset_cs_thres(void);
extern uint8_t *chm_get_current_channel(void);
extern uint8_t *chm_get_chan_info(uint8_t);
extern uint16_t ieee80211_vnd_lora_ie_size(uint32_t);
extern uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern void wifi_log(int, int, int, const char *, ...);
extern uint8_t *ieee80211_add_rates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_xrates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_probe_req_ies(uint8_t *, void *);
extern uint8_t *add_appie(uint8_t *, const uint8_t *);
extern uint8_t *ieee80211_add_dsparams(uint8_t *, void *);
extern uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *, const void *, uint32_t, uint8_t);
extern uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *, uint32_t);
extern uint8_t *ieee80211_vnd_ie_set(uint8_t *, uint32_t);
extern void ieee80211_send_setup(
    struct net80211_node *, struct net80211_ebuf *, uint8_t, uint32_t,
    const uint8_t *, const uint8_t *, const uint8_t *);
extern void ieee80211_set_tx_desc(struct net80211_node *,
                                  struct net80211_ebuf *, uint32_t, uint32_t,
                                  uint32_t);
extern void ieee80211_set_tx_pti(struct net80211_ebuf *, uint32_t);
extern int ic_tx_pkt(struct net80211_ebuf *);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_word(const void *base, unsigned offset)
{
    return *(const volatile alias_u32 *)((uintptr_t)base + offset);
}

static inline uint16_t load_half(const void *base, unsigned offset)
{
    return *(const volatile alias_u16 *)((uintptr_t)base + offset);
}

static inline uint8_t load_byte(const uint8_t *base, unsigned offset)
{
    return ((const volatile uint8_t *)base)[offset];
}

static inline void store_word(void *base, unsigned offset, uint32_t value)
{
    *(volatile alias_u32 *)((uintptr_t)base + offset) = value;
}

static inline void store_half(void *base, unsigned offset, uint16_t value)
{
    *(volatile alias_u16 *)((uintptr_t)base + offset) = value;
}

static inline uint8_t *load_pointer(const void *base, unsigned offset)
{
    return (uint8_t *)(uintptr_t)load_word(base, offset);
}

static inline uint16_t appie_length(unsigned offset)
{
    const uint8_t *ie = load_pointer(&g_ic, offset);
    return ie != 0 ? load_half(ie, 0) : 0;
}

int ieee80211_send_probereq(struct net80211_node *context,
                           const uint8_t *addr1,
                           const uint8_t *addr2,
                           const uint8_t *addr3,
                           const uint8_t *ssid,
                           uint8_t ssid_len,
                           uint32_t mask_index,
                           uint32_t tx_flags)
{
    const struct net80211_vap *rate_owner =
        (const struct net80211_vap *)load_pointer(
            &g_ic, offsetof(struct ieee80211com, sta_vif));

    reset_cs_thres();
    const uint8_t *current = chm_get_current_channel();
    uint8_t *channel = chm_get_chan_info(load_byte(current, 0));
    uint32_t capacity = 34;
    if (channel != 0 &&
        (load_word(channel, offsetof(struct chm_chan_info, flags)) & 0x180u) != 0)
        capacity += 3;

    uint16_t lora_size = ieee80211_vnd_lora_ie_size(NET80211_VND_IE_TYPE_PROBE_REQ);
    uint16_t vendor_size = ieee80211_vnd_ie_size_part0(NET80211_VND_IE_TYPE_PROBE_REQ);
    const uint8_t *rates = (const uint8_t *)&rate_owner->rate_count;
    uint32_t rate_count = load_byte(rates, 0);

    capacity += rate_count < 8 ? rate_count + 2 : 10;
    if (rate_count > 8)
        capacity += rate_count - 6;
    capacity += appie_length(96);   /* g_ic +0x60: unnamed IE pointer */
    capacity += appie_length(NET80211_IC_APPIE(NET80211_APPIE_WPS_PR));
    capacity += appie_length(NET80211_IC_APPIE(NET80211_APPIE_PROBEREQ));
    if (load_word(&g_ic, offsetof(struct ieee80211com, mesh_enabled)) != 0)
        capacity += 71;

    const uint8_t *manufacturer = load_pointer(
        &g_ic, NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_PROBE_REQ));
    if (manufacturer != 0 && load_word(manufacturer, 4) != 0)
        capacity += (uint32_t)load_byte(manufacturer, 8) + 10;
    capacity += (uint32_t)lora_size + vendor_size;

    uint8_t *cursor;
    struct net80211_ebuf *eb = ieee80211_getmgtframe(
        &cursor, sizeof(struct net80211_frame), capacity);
    if (eb == 0) {
        wifi_log(1, 64, 2, "m f probe req l=%d\n",
                 (unsigned)appie_length(96));
        return 1;
    }

    store_half(eb, offsetof(struct net80211_ebuf, hdr_len),
               sizeof(struct net80211_frame));
    uint8_t *p = cursor;
    p[0] = IEEE80211_ELEMID_SSID;
    p[1] = ssid_len;
    p += 2;
    if (ssid_len != 0)
        p = memcpy(p, ssid, ssid_len);

    p = ieee80211_add_rates(p + ssid_len, rates);
    cursor = ieee80211_add_xrates(p, rates);
    cursor = ieee80211_add_probe_req_ies(cursor, &g_ic);

    const uint8_t *ie = load_pointer(&g_ic, 96);
    if (ie != 0)
        cursor = add_appie(cursor, ie);
    ie = load_pointer(&g_ic, NET80211_IC_APPIE(NET80211_APPIE_WPS_PR));
    if (ie != 0)
        cursor = add_appie(cursor, ie);
    cursor = ieee80211_add_dsparams(cursor, channel);

    if (load_word(&g_ic, offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        typedef uint8_t *(*mesh_append_fn)(uint8_t *, const uint8_t *);
        /* The slot is relative to the symbol address, not its contents. */
        mesh_append_fn append =
            (mesh_append_fn)(uintptr_t)load_word(&esp_mesh_quick_funcs, 60);
        cursor = append(cursor, addr1);
    }

    manufacturer = load_pointer(
        &g_ic, NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_PROBE_REQ));
    if (manufacturer != 0) {
        uint32_t data = load_word(manufacturer, 4);
        if (data != 0) {
            uint8_t len = load_byte(manufacturer, 8);
            cursor = ieee80211_add_ie_vendor_esp_manufacturer(
                cursor, manufacturer + 1, data, len);
        }
    }

    cursor = ieee80211_vnd_lora_ie_set(cursor, NET80211_VND_IE_TYPE_PROBE_REQ);
    uint8_t *end = ieee80211_vnd_ie_set(cursor, NET80211_VND_IE_TYPE_PROBE_REQ);
    uint8_t *frame_desc = load_pointer(
        eb, offsetof(struct net80211_ebuf, desc));
    uint32_t header_len = load_half(
        eb, offsetof(struct net80211_ebuf, hdr_len));
    cursor = end;
    uint32_t frame_base = load_word(
        frame_desc, offsetof(struct net80211_lldesc, buf));
    uint16_t body_len = (uint16_t)((uintptr_t)end - frame_base - header_len);
    store_half(eb, offsetof(struct net80211_ebuf, len), body_len);

    store_word(frame_desc, offsetof(struct net80211_lldesc, ctrl),
               load_word(frame_desc, offsetof(struct net80211_lldesc, ctrl)) |
                   LLDESC_OWNER);
    store_word(frame_desc, offsetof(struct net80211_lldesc, ctrl),
               load_word(frame_desc, offsetof(struct net80211_lldesc, ctrl)) |
                   LLDESC_EOF);
    store_word(frame_desc, offsetof(struct net80211_lldesc, ctrl),
               load_word(frame_desc, offsetof(struct net80211_lldesc, ctrl)) &
                   ~LLDESC_SOSF);
    uint32_t length_field = ((header_len + body_len) & LLDESC_SIZE_M) << LLDESC_LENGTH_S;
    store_word(frame_desc, offsetof(struct net80211_lldesc, ctrl),
               (load_word(frame_desc,
                          offsetof(struct net80211_lldesc, ctrl)) &
                ~LLDESC_LENGTH_M) |
                   length_field);

    ieee80211_send_setup(context, eb, IEEE80211_FC0_SUBTYPE_PROBE_REQ, 16,
                         addr1, addr2, addr3);
    ieee80211_set_tx_desc(context, eb, 7, 48, tx_flags);
    ieee80211_set_tx_pti(eb, 5);

    uint8_t *tx_desc = load_pointer(
        eb, offsetof(struct net80211_ebuf, txdesc));
    store_word(tx_desc, offsetof(struct net80211_txdesc, control),
               (load_word(tx_desc,
                          offsetof(struct net80211_txdesc, control)) &
                0xfffdffffu) |
               ((tx_flags & 1u) << 17));
    /* the caller's tx_cb[] slot (enum net80211_tx_cb) */
    store_word(tx_desc, offsetof(struct net80211_txdesc, cb_mask),
               UINT32_C(1) << (mask_index & 31u));
    return ic_tx_pkt(eb);
}
