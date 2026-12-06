/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t sta_recv_assoc_ic_bytes[] __asm__("g_ic");
extern void **sta_recv_assoc_osi_slots __asm__("g_osi_funcs_p");
extern void **esp_mesh_quick_funcs;

#define IC_ADDR(member) \
    (sta_recv_assoc_ic_bytes + NET80211_IC_OFFSET(member))
#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define OSI_SLOT(member) \
    sta_recv_assoc_osi_slots[offsetof(struct wifi_osi_funcs, member) / \
                             sizeof(void *)]
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ieee80211_sta_new_state(void *, uint32_t, uint32_t);
extern uint8_t *ieee80211_find_ie(uint8_t, const uint8_t *, uint32_t);
extern void sta_assoc_comeback(void);
extern void ieee80211_setup_rates(void *, const uint8_t *, const uint8_t *,
                                  uint32_t);
extern int ieee80211_parse_wmeparams(void *, const uint8_t *);
extern void ieee80211_wme_updateparams(void *, void *);
extern void ieee80211_ht_node_init(void *);
extern void ieee80211_ht_updateparams(void *, const uint8_t *, const uint8_t *);
extern void ieee80211_setup_htrates(void *, const uint8_t *, uint32_t);
extern void ieee80211_setup_basic_htrates(void *, const uint8_t *);
extern uint32_t sta_is_bss_max_idle_enabled(void);
extern void ieee80211_set_bss_max_idle_period(void *, const uint8_t *);
extern void ieee80211_parse_obss_scan_param(void *, const uint8_t *);
extern void ieee80211_set_shortslottime(void *, uint32_t);
extern void ic_update_sta_tsf(uint32_t, uint32_t, uint32_t);
extern void ieee80211_setup_lr_rates(void *, const uint8_t *, uint32_t);
extern int ieee80211_is_lr_only(void *);
extern void ieee80211_setup_phy_mode(void *, uint32_t);
extern void wifi_set_rx_policy(uint32_t);

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

static inline uint32_t load_word(const void *p)
{
    return *(const word_alias *)p;
}

static inline void store_word(void *p, uint32_t v)
{
    *(word_alias *)p = v;
}

static inline void store_half(void *p, uint16_t v)
{
    *(half_alias *)p = v;
}

static inline uint16_t le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static inline uint32_t le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* The mesh slots are addressed from the symbol itself, unlike the OS slots. */
static inline uintptr_t mesh_slot(unsigned offset)
{
    return load_word((const void *)((uintptr_t)&esp_mesh_quick_funcs + offset));
}

int sta_recv_assoc(uint8_t *node, const uint8_t *frame, const uint8_t *end,
                   uint32_t arg, int32_t rssi)
{
    typedef void (*timer_op)(void *);
    typedef void (*timer_setfn)(void *, void *, void *);
    typedef void (*timer_arm_us)(void *, uint32_t, uint32_t);
    typedef int (*mesh_match)(const uint8_t *, const uint8_t *);
    typedef int (*mesh_test)(const uint8_t *);
    typedef void (*mesh_apply)(uint32_t, const uint8_t *, const uint8_t *,
                               int32_t);
    typedef void (*mesh_apply_addr)(const uint8_t *, const uint8_t *);
    typedef void (*mesh_apply_extra)(uint32_t, const uint8_t *,
                                     const uint8_t *, uint32_t);
    typedef void (*vendor_payload_cb)(uint32_t, const uint8_t *,
                                      const uint8_t *, const uint8_t *,
                                      uint32_t, int32_t);
    typedef void (*vendor_ie_cb)(void *, uint32_t, const uint8_t *,
                                 const uint8_t *, int32_t);
    typedef int (*security_cb)(const uint8_t *, uint32_t, const uint8_t *,
                               uint32_t);

    uint8_t *owner = node
                         ? (uint8_t *)(uintptr_t)load_word(NODE_ADDR(node, vap))
                         : 0;
    if (!owner) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_sta.c", 2911u);
        for (;;) {
        }
    }

    const struct net80211_frame *header =
        (const struct net80211_frame *)frame;
    const struct net80211_assoc_resp_body *response =
        (const struct net80211_assoc_resp_body *)(header + 1);
    uint16_t capability = le16((const uint8_t *)&response->capinfo);
    uint16_t status = le16((const uint8_t *)&response->status);
    uint16_t assoc_id = le16((const uint8_t *)&response->assoc_id);
    const uint8_t *ie = (const uint8_t *)(response + 1);

    if (status != IEEE80211_STATUS_SUCCESS) {
        if (status == IEEE80211_STATUS_ASSOC_REJECTED_TEMP) {
            const uint8_t *timeout = ieee80211_find_ie(
                IEEE80211_ELEMID_TIMEOUT, ie,
                (uint32_t)((uintptr_t)end - (uintptr_t)ie));
            if (timeout && (uintptr_t)end >= (uintptr_t)timeout + 7u &&
                timeout[2] == 3) {
                uint32_t delay = le32(timeout + 3);
                if (delay != 0) {
                    if (delay > 5000u) {
                        wifi_log(1, 4, 1, "Association refused temporarily, comeback time %lu (TUs) too long, max allowed 5000 (TUs)",
                                 (unsigned)delay);
                    } else {
                        uint8_t retries =
                            (uint8_t)(*NODE_ADDR(node,
                                                assoc_comeback_retries) + 1u);
                        *NODE_ADDR(node, assoc_comeback_retries) = retries;
                        if (retries <= 1u) {
                            void *first_timer = VAP_ADDR(owner, mlme_timer);
                            void *comeback_timer =
                                VAP_ADDR(owner, assoc_comeback_timer);
                            wifi_log(1, 4, 3, "Association refused temporarily time %lu, comeback time %lu (TUs)",
                                     (unsigned long)delay, (unsigned long)(delay + 100u));
                            ((timer_op)OSI_SLOT(_timer_disarm))(first_timer);
                            ((timer_op)OSI_SLOT(_timer_done))(first_timer);
                            ((timer_op)OSI_SLOT(_timer_disarm))(comeback_timer);
                            ((timer_op)OSI_SLOT(_timer_done))(comeback_timer);
                            ((timer_setfn)OSI_SLOT(_timer_setfn))(
                                comeback_timer, (void *)sta_assoc_comeback, 0);
                            delay = le32(timeout + 3);
                            ((timer_arm_us)OSI_SLOT(_timer_arm_us))(
                                comeback_timer, (delay + 100u) << 10, 0);
                            return 0;
                        }
                        wifi_log(1, 4, 1, "Association refused too many times, max allowed 1");
                    }
                    ieee80211_sta_new_state(sta_recv_assoc_ic_bytes,
                        NET80211_S_INIT,
                        (WIFI_REASON_ASSOC_COMEBACK_TIME_TOO_LONG << 8) |
                            IEEE80211_FC0_SUBTYPE_ASSOC_RESP);
                    return 0;
                }
            }
        }

        if (status == IEEE80211_STATUS_BASIC_RATE_MISMATCH)
            wifi_log(1, 4, 1, "Set status to INIT, status:%d(Refused basic rates mismatch). maybe AP accept 11ax-only clients...", 18u);
        else
            wifi_log(1, 4, 1, "Set status to INIT");
        ieee80211_sta_new_state(sta_recv_assoc_ic_bytes, NET80211_S_INIT,
                                ((uint32_t)status << 8) |
                                    IEEE80211_FC0_SUBTYPE_ASSOC_RESP);
        return -1;
    }

    const uint8_t *rates = 0, *extended_rates = 0, *wme = 0;
    const uint8_t *ht_cap = 0, *ht_info = 0, *rsn = 0, *extension = 0;
    const uint8_t *obss = 0, *max_idle = 0, *extended_cap = 0;
    const uint8_t *mesh_first = 0, *mesh_second = 0, *mesh_extra = 0;
    uint32_t extension_len = 0;
    const uint8_t *peer = header->addr2;

    for (;;) {
        int32_t remaining = (int32_t)((uintptr_t)end - (uintptr_t)ie);
        if (remaining <= 1)
            break;

        unsigned len = ie[1];
        if ((int32_t)(len + 1u) >= remaining)
            return -1;

        switch (ie[0]) {
        case IEEE80211_ELEMID_RATES:
            rates = ie;
            break;
        case IEEE80211_ELEMID_HTCAP:
            ht_cap = ie;
            break;
        case IEEE80211_ELEMID_RSN:
            rsn = ie;
            break;
        case IEEE80211_ELEMID_XRATES:
            extended_rates = ie;
            break;
        case IEEE80211_ELEMID_HTINFO:
            ht_info = ie;
            break;
        case IEEE80211_ELEMID_OBSS_SCAN:
            obss = ie;
            break;
        case IEEE80211_ELEMID_BSS_MAX_IDLE:
            max_idle = ie;
            break;
        case IEEE80211_ELEMID_EXTCAP:
            extended_cap = ie;
            break;
        case IEEE80211_ELEMID_EXTENSION:
            if (len == 0) {
                wifi_log(1, 4, 2, "eid = 255, invalid length:%d", (int)len);
            } else if (ie[2] == IEEE80211_ELEM_EXT_OWE_DH) {
                extension = ie;
                extension_len = len;
            }
            break;
        case IEEE80211_ELEMID_VENDOR:
            if (len >= 4 && le32(ie + 2) == 0x02f25000u) {
                wme = ie;
                break;
            }
            if (load_word(IC_ADDR(vnd_lora_ie)) && len >= 4 &&
                le32(ie + 2) == 0x0734fe18u) {
                ieee80211_setup_lr_rates(node, ie + 7, 0);
                if (ieee80211_is_lr_only(node))
                    ieee80211_setup_phy_mode(node, 0);
                break;
            }
            if (load_word(VAP_ADDR(owner, flags_ht)) &
                IEEE80211_FHT_VENDOR_HT) {
                if (len >= 4) {
                    uint32_t type = le32(ie + 2);
                    if ((type == 0x334c9000u && !ht_cap) ||
                        (type == 0x344c9000u && !ht_info))
                        ht_cap = ie;
                }
                break;
            }
            if (load_word(IC_ADDR(mesh_enabled)) &&
                ((mesh_match)mesh_slot(8))(ie, peer) == 0) {
                if (((mesh_test)mesh_slot(76))(ie))
                    mesh_first = ie;
                else if (((mesh_test)mesh_slot(80))(ie))
                    mesh_second = ie;
                else if (((mesh_test)mesh_slot(104))(ie))
                    mesh_extra = ie;
                break;
            }

            len = ie[1];
            if (len >= 4) {
                uint32_t type = le32(ie + 2);
                if (type == 0xdd34fe18u) {
                    uintptr_t cb = load_word(IC_ADDR(user_ie_mfr_recv_cb));
                    if (cb)
                        ((vendor_payload_cb)cb)(
                            4, peer, ie + 7, ie + 10,
                            (uint8_t)(len - 8u), rssi);
                } else if ((type & 0x00ffffffu) != 0x0034fe18u) {
                    uintptr_t cb = load_word(IC_ADDR(vnd_ie_cb));
                    if (cb)
                        ((vendor_ie_cb)cb)(
                            (void *)(uintptr_t)load_word(IC_ADDR(vnd_ie_cb_ctx)),
                            4, peer, ie, rssi);
                }
            }
            break;
        default:
            break;
        }

        ie += (unsigned)ie[1] + 2u;
    }

    if (!rates || rates[1] > 15 ||
        (extended_rates && (unsigned)rates[1] + extended_rates[1] > 15u))
        return -1;

    ieee80211_setup_rates(node, rates, extended_rates, 47);
    store_half(NODE_ADDR(node, capinfo), capability);
    store_half(NODE_ADDR(node, associd), assoc_id);
    if (load_word(VAP_ADDR(owner, assoc_clock)) == 0)
        store_word(VAP_ADDR(owner, assoc_clock),
                   *(volatile const uint32_t *)(uintptr_t)0x60035000u);

    if ((load_word(VAP_ADDR(owner, flags)) & NET80211_VAP_F_WME) && wme &&
        ieee80211_parse_wmeparams(node, wme) >= 0) {
        store_word(NODE_ADDR(node, flags),
                   load_word(NODE_ADDR(node, flags)) | NET80211_NODE_F_QOS);
        ieee80211_wme_updateparams(node, NODE_ADDR(node, wme_param_count));
    } else {
        store_word(NODE_ADDR(node, flags),
                   load_word(NODE_ADDR(node, flags)) & ~NET80211_NODE_F_QOS);
    }

    if (ht_cap && ht_info &&
        (load_word(VAP_ADDR(owner, flags_ht)) & IEEE80211_FHT_HT)) {
        ieee80211_ht_node_init(node);
        ieee80211_ht_updateparams(node, ht_cap, ht_info);
        ieee80211_setup_htrates(node, ht_cap, 48);
        ieee80211_setup_basic_htrates(node, ht_info);
    }

    if (max_idle && sta_is_bss_max_idle_enabled())
        ieee80211_set_bss_max_idle_period(node, max_idle);

    if (load_word(IC_ADDR(mesh_enabled))) {
        ((mesh_apply)mesh_slot(4))(arg, peer, mesh_first, rssi);
        ((mesh_apply_addr)mesh_slot(20))(peer, mesh_second);
        ((mesh_apply_extra)mesh_slot(24))(arg, peer, mesh_extra, 0);
    }

    if (load_word(IC_ADDR(ht2040_flags)) &
        NET80211_IC_HT2040_COEX_ENABLED) {
        store_word(NODE_ADDR(node, ht2040_coex), 0);
        if (extended_cap && (extended_cap[2] & 1u)) {
            store_word(NODE_ADDR(node, ht2040_coex), 1);
            wifi_log(1, 4, 4, "ap support 2040 coexit");
        }
        ieee80211_parse_obss_scan_param(node, obss);
    }

    ieee80211_set_shortslottime(sta_recv_assoc_ic_bytes,
                               le16(NODE_ADDR(node, capinfo)) &
                                   IEEE80211_CAPINFO_SHORTSLOT);
    if ((uint8_t)(*NODE_ADDR(node, phy_mode) - 2u) <= 1u &&
        (le16(NODE_ADDR(node, erp_info)) & 2u))
        store_word(IC_ADDR(flags),
                   load_word(IC_ADDR(flags)) | NET80211_IC_F_USEPROT);
    else
        store_word(IC_ADDR(flags),
                   load_word(IC_ADDR(flags)) & ~NET80211_IC_F_USEPROT);

    uintptr_t device = load_word(IC_ADDR(cnx_mgr));
    uint32_t tsf0 = load_word(NODE_ADDR(node, local_tsf));
    uint32_t tsf1 = load_word(NODE_ADDR(node, bss_tsf));
    uint32_t tsf2 = load_word(NODE_ADDR(node, bss_tsf) + sizeof(uint32_t));
    store_word((void *)(device + NET80211_CNX_OFFSET(current_bss)),
               (uint32_t)(uintptr_t)node);
    ic_update_sta_tsf(tsf0, tsf1, tsf2);

    if (*IC_ADDR(sta_security.authmode) == NET80211_AUTH_WPA3_OWE) {
        uintptr_t security = load_word(IC_ADDR(wpa_cb));
        security_cb check = (security_cb)(uintptr_t)
            load_word((const void *)(security +
                      offsetof(struct wpa_funcs,
                               owe_process_assoc_resp)));
        int result = check(rsn, rsn ? rsn[1] : 0, extension, extension_len);
        if (result == -1) {
            wifi_log(1, 4, 1, "Processing association response failed");
            return -1;
        }
        if (result == 1) {
            ieee80211_sta_new_state(sta_recv_assoc_ic_bytes,
                NET80211_S_INIT, IEEE80211_STATUS_INVALID_PMKID << 8);
            return -1;
        }
    }

    wifi_log(1, 12, 4, "filter: set rx policy=%d", 6);
    wifi_set_rx_policy(6);
    ieee80211_sta_new_state(sta_recv_assoc_ic_bytes, NET80211_S_RUN, arg);
    *NODE_ADDR(node, assoc_comeback_retries) = 0;
    return 0;
}

#undef VAP_ADDR
#undef OSI_SLOT
#undef NODE_ADDR
#undef IC_ADDR
