/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"
#include "net80211/wifi_defs.h"

/*
 * SoftAP management receive. The retail code reads most fields here as
 * unaligned (byte-assembled) words and halfwords; W()/H() and their
 * lvalue forms LW()/LH() keep that access pattern.
 */

extern uint8_t *g_misc_nvs;
extern uint8_t esp_mesh_quick_funcs[];
extern uint8_t g_hmac_cnt[];
extern uint8_t ccmp[];
extern const uint8_t ieee80211_ethbroadcast[6];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern struct net80211_node *cnx_node_search(const uint8_t *);
extern struct net80211_node *cnx_node_alloc(const uint8_t *);
extern void cnx_node_leave(void *);
extern void cnx_node_join(void *, uint32_t);
extern void cnx_rc_update_rssi(void *, int, uint32_t);
extern void ieee80211_send_deauth_no_bss(void *, const uint8_t *, uint32_t);
extern int ieee80211_send_mgmt(void *, uint32_t, uint32_t);
extern void ieee80211_send_proberesp(void *, const uint8_t *, uint32_t);
extern void ieee80211_parse_beacon(void *, void *, void *, uint32_t, int);
extern uint8_t *ieee80211_find_ie(uint8_t, const uint8_t *, uint32_t);
extern int is_esp_mesh_assoc(const uint8_t *);
extern int is_esp_manufacturer_oui(const uint8_t *);
extern int is_non_esp_oui(const uint8_t *);
extern void esp_wifi_get_event_mask(uint32_t *);
extern void wifi_event_post(uint32_t, void *, uint32_t);
extern void hostap_auth_open(void *, void *, int, uint32_t, uint32_t, uint32_t);
extern void hostap_handle_timer(void *);
extern int hostap_query_mac_in_list(const uint8_t *, uint32_t);
extern int hostap_add_in_mac_list(const uint8_t *, uint32_t);
extern int hostap_del_mac_info_from_list(const uint8_t *, uint32_t);
extern void ap_try_sa_query_process(void *);
extern void ic_del_key(int);
extern void ieee80211_pwrsave_node_cleanup(void *);
extern void ieee80211_psq_init(void *, uint32_t);
extern void ieee80211_ht_node_cleanup(void *);
extern void ieee80211_ht_node_init(void *);
extern void ieee80211_ht_updatehtcap(void *, const uint8_t *);
extern int hostap_ht_operation_update(void *);
extern void ieee80211_update_channel(void *);
extern uint32_t chm_get_current_band(void);
extern void ieee80211_set_phy_bw(uint32_t, uint32_t, uint32_t);
extern void ieee80211_setup_lr_rates(void *, const uint8_t *, uint32_t);
extern int8_t ieee80211_setup_rates(void *, const uint8_t *, const uint8_t *,
                                  uint32_t);
extern int ieee80211_is_lr_only(void *);
extern void ieee80211_setup_phy_mode(void *, uint32_t);
extern int ieee80211_ccmp_decrypt(void *, void *);
extern int ieee80211_decrypt_espnow_pkt(void *);
extern uint8_t *get_iav_key(const uint8_t *);
extern int ic_is_mgmt_hwdecr_enabled(uint32_t);
extern int ieee80211_is_action_category_robust(int);
extern int offchan_in_progress(void);
extern int offchan_recv_action(void *, void *, uint32_t, uint32_t);
extern void ieee80211_recv_action(void *, void *, void *, void *);

_Static_assert(sizeof(void *) == 4 && sizeof(int) == 4,
               "This translation unit requires ILP32");

typedef struct __attribute__((packed, may_alias)) { uint16_t v; } Half;
typedef struct __attribute__((packed, may_alias)) { uint32_t v; } Word;

#define H(p, n) (((Half *)((uint8_t *)(p) + (n)))->v)
#define W(p, n) (((Word *)((uint8_t *)(p) + (n)))->v)
#define PTR(p, n) ((uint8_t *)(uintptr_t)W(p, n))
#define FN(t, p, n) ((t)(uintptr_t)W(p, n))
#define LW(lvalue) W(&(lvalue), 0)
#define LH(lvalue) H(&(lvalue), 0)
#define BYTE(p, n) (((uint8_t *)(p))[n])
#define BYTE_PTR(p, n) ((uint8_t *)(p) + (n))
#define MESH(t, n) FN(t, esp_mesh_quick_funcs, n)
#define OSI(t, field) FN(t, &g_osi_funcs_p->field, 0)
/* nodes[0] of the SoftAP VAP is its own BSS node. */
#define AP_BSS(vap) ((struct net80211_node *)PTR(&(vap)->nodes[0], 0))
#define NODE_KEY(node) PTR(&g_ic.keys[(node)->key_index], 0)
#define LOG(level, ...) wifi_log(1, 4, (level), __VA_ARGS__)
#define MACFMT "%02x:%02x:%02x:%02x:%02x:%02x"
#define MAC(p) (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
               (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

typedef void (*PointerCall)(void *);
typedef void (*TimerSet)(void *, void (*)(void *), void *);
typedef void (*TimerArm)(void *, uint32_t, int);
typedef int (*MeshOne)(const uint8_t *);
typedef int (*MeshTwo)(const uint8_t *, const uint8_t *);
typedef void (*MeshAssoc)(int, const uint8_t *, const uint8_t *, void *);
typedef void (*EspVendor)(uint32_t, const uint8_t *, const uint8_t *,
                          const uint8_t *, uint8_t, int);
typedef int (*OtherVendor)(void *, uint32_t, const uint8_t *,
                           const uint8_t *, int);
typedef int (*SaeAuth)(void *, uint32_t, uint32_t, void *, void *);

static int32_t distance32(const uint8_t *end, const uint8_t *p)
{
    return (int32_t)((uintptr_t)end - (uintptr_t)p);
}

/* WIFI_MAC_CLOCK_REG: the microsecond stamp hostap_handle_timer() compares. */
static uint32_t mac_timer(void)
{
    return *(volatile uint32_t *)(uintptr_t)0x60035000u;
}

static void stop_timer(void *timer)
{
    OSI(PointerCall, _timer_disarm)(timer);
    OSI(PointerCall, _timer_done)(timer);
}

/* (Re)start the node's 2 s periodic inactivity timer. */
static void start_node_timer(struct net80211_node *node)
{
    void *timer = node->inact_timer;
    stop_timer(timer);
    OSI(TimerSet, _timer_setfn)(timer, hostap_handle_timer, node);
    OSI(TimerArm, _timer_arm)(timer, 2000, 1);
}

static void update_ht_operation(struct net80211_vap *vap)
{
    if (hostap_ht_operation_update(vap) > 0)
        g_ic.beacon_update_pending = 1;
}

static void vendor_notify(uint32_t kind, const uint8_t *src,
                          const uint8_t *ie, unsigned len, int rssi,
                          int probe, int *result)
{
    if (is_esp_manufacturer_oui(ie)) {
        EspVendor cb = FN(EspVendor, &g_ic.user_ie_mfr_recv_cb, 0);
        if (cb) {
            if (probe)
                len = ie[1];
            cb(kind, src, ie + 7, ie + 10, (uint8_t)(len - 8), rssi);
        }
    } else if (is_non_esp_oui(ie)) {
        OtherVendor cb = FN(OtherVendor, &g_ic.vnd_ie_cb, 0);
        if (cb)
            (void)cb(PTR(&g_ic.vnd_ie_cb_ctx, 0), kind, src, ie, rssi);
        cb = FN(OtherVendor, &g_ic.vnd_ie_cb_with_ret, 0);
        if (cb)
            *result = cb(PTR(&g_ic.vnd_ie_cb_with_ret_ctx, 0), kind, src, ie, rssi);
    }
}

static int ssid_matches(const uint8_t *ie, unsigned len)
{
    struct wifi_nvs *nvs = g_wifi_nvs;
    /* ap.ssid: 32-bit length, then the SSID bytes. */
    return len == W(nvs->ap_ssid, 0) && memcmp(ie + 2, nvs->ap_ssid + 4, len) == 0;
}

static void recv_probe(struct net80211_vap *vap, uint8_t *frame, uint8_t *ie,
                       uint8_t *end, int rssi, uint8_t *scratch)
{
    const uint8_t *ssid = NULL, *rates = NULL, *xrates = NULL;
    const uint8_t *mesh = NULL;
    const uint8_t *src =
        frame + offsetof(struct net80211_frame, addr2);
    unsigned channel = 0;
    int result = 0;

    ++H(g_hmac_cnt, 32);
    if (LW(vap->state) != NET80211_S_RUN)
        return;

    while (distance32(end, ie) > 1) {
        unsigned len = ie[1];
        if ((int32_t)(len + 1) >= distance32(end, ie))
            return;
        switch (ie[0]) {
        case IEEE80211_ELEMID_SSID:
            ssid = ie;
            break;
        case IEEE80211_ELEMID_RATES:
            rates = ie;
            break;
        case IEEE80211_ELEMID_DSPARMS:
            channel = ie[2];
            break;
        case IEEE80211_ELEMID_XRATES:
            xrates = ie;
            break;
        case IEEE80211_ELEMID_VENDOR:
            if (LW(g_ic.mesh_enabled) && MESH(MeshOne, 76)(ie)) {
                if (!MESH(MeshTwo, 8)(ie, src))
                    mesh = ie;
            } else {
                vendor_notify(1, src, ie, len, rssi, 1, &result);
            }
            break;
        }
        ie += ie[1] + 2;
    }

    if (LW(g_ic.vnd_ie_cb_with_ret) && result)
        return;
    if (!rates || rates[1] > 15 || (xrates && xrates[1] > 15 - rates[1]))
        return;
    if (!ssid || ssid[1] > 32)
        return;
    unsigned len = ssid[1];
    if (channel && channel != vap->chan[0])
        return;
    if ((!LW(g_ic.mesh_enabled) || !mesh) && g_wifi_nvs->ap_hidden == 1 && !len)
        return;
    if (len && !ssid_matches(ssid, len))
        return;
    if ((LW(g_ic.flags) & 0x08000000u) && !len)
        return;

    uint32_t event_mask = 0;
    esp_wifi_get_event_mask(&event_mask);
    if (!(event_mask & 1)) {
        W(scratch, offsetof(struct wifi_event_ap_probe_req_rx, rssi)) =
            (uint32_t)rssi;
        memcpy(scratch + offsetof(struct wifi_event_ap_probe_req_rx, mac),
               src, 6);
        LOG(4, "ap send AP_PROBEREQRECVED event");
        wifi_event_post(NET80211_WIFI_EVENT_AP_PROBEREQRECVED, scratch,
                        sizeof(struct wifi_event_ap_probe_req_rx));
    }

    if (LW(g_ic.mesh_enabled) && mesh) {
        if (MESH(MeshTwo, 36)(mesh, src))
            return;
        if (memcmp(frame + offsetof(struct net80211_frame, addr3),
                   ieee80211_ethbroadcast, 6) == 0)
            return;
    }

    struct net80211_node *bss = AP_BSS(vap);
    uint32_t legacy_only = 0;
    if (!xrates) {
        legacy_only = 1;
        unsigned count = rates[1];
        for (unsigned i = 0; i < count; ++i) {
            unsigned rate = rates[2 + i] & 127u;
            if (rate > 22 || !(0x00400814u & (1u << rate))) {
                legacy_only = 0;
                break;
            }
        }
    }
    ieee80211_send_proberesp(bss, src, legacy_only);
}

static void recv_auth(struct net80211_vap *vap, uint8_t *frame, unsigned len,
                      uint8_t *end, const uint8_t *mac, int rssi,
                      uint32_t rxarg, uint8_t *scratch)
{
    const uint8_t *src =
        frame + offsetof(struct net80211_frame, addr2);
    ++g_hmac_cnt[34];
    if (LW(vap->state) != NET80211_S_RUN ||
        memcmp(frame + offsetof(struct net80211_frame, addr3), mac, 6) != 0 ||
        len < sizeof(struct net80211_auth_body))
        return;

    uint8_t *auth = frame + sizeof(struct net80211_frame);
    uint32_t flags = LW(g_ic.flags);
    unsigned algorithm = H(auth, offsetof(struct net80211_auth_body, algorithm));
    unsigned seq = H(auth, offsetof(struct net80211_auth_body, sequence));
    unsigned status = H(auth, offsetof(struct net80211_auth_body, status));
    if (flags & 0x04000000u)
        return;

    if (algorithm == IEEE80211_AUTH_ALG_OPEN) {
        uint8_t *ie = auth + sizeof(struct net80211_auth_body);
        int mesh = len >= 8 && ie[0] == 221 && is_esp_mesh_assoc(ie);
        struct net80211_node *bss = AP_BSS(vap);
        uint32_t mesh_enabled = LW(g_ic.mesh_enabled);
        bss->is_mesh = (uint8_t)mesh;
        if (!mesh_enabled) {
            if (mesh) {
                ieee80211_send_deauth_no_bss(bss, src, 105);
                return;
            }
        } else if (!mesh) {
            if (!bss->non_mesh_connections)
                ieee80211_send_deauth_no_bss(bss, src, 5);
            else
                hostap_auth_open(bss, frame, rssi, rxarg, seq, status);
            return;
        } else {
            memcpy(scratch, src, 6);
            ++scratch[5];
            int reason;
            if (MESH(MeshTwo, 8)(ie, scratch))
                reason = 107;
            else
                reason = MESH(MeshTwo, 32)(ie, src);
            if (reason) {
                ieee80211_send_deauth_no_bss(AP_BSS(vap), src,
                                             (uint16_t)reason);
                return;
            }
        }
        hostap_auth_open(AP_BSS(vap), frame, rssi, rxarg, seq, status);
        AP_BSS(vap)->is_mesh = 0;
        return;
    }

    if (algorithm != IEEE80211_AUTH_ALG_SAE)
        return;

    if (frame[offsetof(struct net80211_frame, fc1)] & IEEE80211_FC1_RETRY) {
        struct net80211_node *node = cnx_node_search(src);
        if (node && node->sae_auth_seq == seq) {
            LOG(4, "Drop duplicate SAE auth: seq=%d bss%p", (int)seq, (void *)node);
            return;
        }
    }

    struct net80211_node *bss = AP_BSS(vap);
    struct net80211_vap *auth_vap = bss ? (struct net80211_vap *)PTR(&bss->vap, 0) : NULL;
    if (!auth_vap) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_hostap.c", 1797);
        for (;;)
            ;
    }
    if ((uint8_t)(BYTE(auth_vap,
                       offsetof(struct net80211_vap, dot11_authmode)) -
                  NET80211_DOT11_AUTH_OPEN) <=
        NET80211_DOT11_AUTH_SHARED - NET80211_DOT11_AUTH_OPEN) {
        void *p = PTR(&auth_vap->challenge, 0);
        if (p) {
            OSI(PointerCall, _free)(p);
            LW(auth_vap->challenge) = 0;
        }
        return;
    }

    struct wifi_nvs *nvs = g_wifi_nvs;
    /* WPA3-Personal (6) and WPA2/WPA3 (7) SoftAPs accept SAE. */
    if ((uint8_t)(nvs->ap_authmode - WIFI_AUTH_WPA3_PSK) >
            WIFI_AUTH_WPA2_WPA3_PSK - WIFI_AUTH_WPA3_PSK &&
        !nvs->ap_wpa3_com) {
        LOG(4, "Wrong authmode and wpa3 compatible mode disabled");
        return;
    }

    struct net80211_node *node = cnx_node_search(src);
    if (!node) {
        if (seq == 2)
            return;
        node = cnx_node_alloc(src);
        if (!node) {
            LOG(3, "max connection, deauth!");
            ieee80211_send_deauth_no_bss(AP_BSS(auth_vap), src, 5);
            return;
        }
        start_node_timer(node);
    } else if (seq == 1) {
        uint32_t node_flags = LW(node->flags);
        if (node_flags & NET80211_NODE_F_CONNECTED) {
            LOG(3, "WPA3 SAE " MACFMT " start reauthentication", MAC(node->macaddr));
            memcpy(scratch +
                       offsetof(struct wifi_event_ap_stadisconnected, mac),
                   node->macaddr, 6);
            scratch[offsetof(struct wifi_event_ap_stadisconnected, aid)] =
                (uint8_t)LH(node->associd);
            /* Retail leaves is_mesh_child unwritten. */
            H(scratch,
              offsetof(struct wifi_event_ap_stadisconnected, reason)) = 2;
            wifi_event_post(NET80211_WIFI_EVENT_AP_STADISCONNECTED,
                            scratch,
                            sizeof(struct wifi_event_ap_stadisconnected));
            node->pmf_enabled = 0;
        } else {
            LW(node->flags) =
                node_flags & ~NET80211_NODE_F_ASSOC_PENDING;
        }
    }

    node->sae_auth_seq = (uint8_t)seq;
    LW(node->last_rx_time) = mac_timer();
    if (seq != 1 && seq != 2)
        return;

    SaeAuth sae = FN(SaeAuth, &((struct wpa_funcs *)PTR(&g_ic.wpa_cb, 0))->wpa3_hostap_handle_auth, 0);
    if (!sae) {
        if (seq == 1)
            LOG(1, "null wpa3_hostap_handle_auth");
        else
            LOG(1, "null wpa3_hostap_handle_auth");
        return;
    }
    uint8_t *ie = auth + sizeof(struct net80211_auth_body);
    if (sae(ie, (uint32_t)distance32(end, ie), seq,
            (void *)(uintptr_t)status, node->macaddr)) {
        LOG(3, "Removing the station " MACFMT, MAC(node->macaddr));
        cnx_node_leave(node);
    }
}

static void queue_assoc_reply(struct net80211_node *node, const uint8_t *src,
                              uint32_t reply)
{
    int added = hostap_add_in_mac_list(src, 3);
    if (ieee80211_send_mgmt(node, reply, 30) && !added)
        (void)hostap_del_mac_info_from_list(src, 3);
}

static void reset_associated_node(struct net80211_node *node, struct net80211_vap *vap)
{
    stop_timer(node->sa_query_retry_timer);
    stop_timer(node->sa_query_timeout_timer);
    start_node_timer(node);

    ic_del_key(node->key_index);
    OSI(PointerCall, _free)(NODE_KEY(node));
    LW(g_ic.keys[node->key_index]) = 0;
    ieee80211_pwrsave_node_cleanup(node);

    if (LH(node->htcap) & IEEE80211_HTCAP_40INTOLERANT) {
        --BYTE(vap, offsetof(struct net80211_vap, ht40_intolerant_count));
        if (!BYTE(vap,
                  offsetof(struct net80211_vap, ht40_intolerant_count)) &&
            (LW(vap->flags_ht) & IEEE80211_FHT_USEHT40)) {
            ieee80211_set_phy_bw(1, 2, chm_get_current_band());
            ieee80211_update_channel(vap->chan);
        }
    }
    if (LW(node->flags) & NET80211_NODE_F_HT) {
        ieee80211_ht_node_cleanup(node);
    } else if (node->nonht_counted) {
        node->nonht_counted = 0;
        if (vap->nonht_sta_count)
            --vap->nonht_sta_count;
    }
    update_ht_operation(vap);

    LH(g_ic.aid_bitmap) &= (uint16_t)~(1u << (LH(node->associd) & 31u));
    node->auth_pending = 1;
    uint32_t time = mac_timer();
    LH(node->associd) = 0;
    LW(node->last_rx_time) = time;
    ieee80211_psq_init(node->psq, 0);
    LW(node->flags) = 0x03820020u;
}

static void recv_assoc(struct net80211_node *node, struct net80211_vap *vap, uint8_t *frame,
                       unsigned len, uint8_t *end, const uint8_t *mac,
                       int reassoc, int rssi, uint8_t *scratch)
{
    const uint8_t *src =
        frame + offsetof(struct net80211_frame, addr2);
    uint32_t reply = reassoc ? IEEE80211_FC0_SUBTYPE_REASSOC_RESP
                             : IEEE80211_FC0_SUBTYPE_ASSOC_RESP;
    unsigned fixed_len = reassoc ? sizeof(struct net80211_reassoc_req_body)
                                 : sizeof(struct net80211_assoc_req_body);

    ++g_hmac_cnt[35];
    LOG(4, "ap recv assoc/reassoc request");
    if (LW(vap->state) != NET80211_S_RUN ||
        memcmp(frame + offsetof(struct net80211_frame, addr3), mac, 6) != 0 ||
        len < fixed_len)
        return;

    uint8_t *ie = frame + sizeof(struct net80211_frame) + fixed_len;
    const uint8_t *ssid = ieee80211_find_ie(
        IEEE80211_ELEMID_SSID, ie, len - fixed_len);
    if (!ssid || ssid[1] > 32 || (ssid[1] && !ssid_matches(ssid, ssid[1])))
        return;

    if (!cnx_node_search(src) && !reassoc) {
        ieee80211_send_deauth_no_bss(AP_BSS(vap), src, 9);
        return;
    }

    uint32_t flags = LW(node->flags);
    if (flags & NET80211_NODE_F_ASSOC_PENDING) {
        LOG(4, "Ignore immediate assoc req as processing other assoc req for " MACFMT, MAC(node->macaddr));
        return;
    }
    LW(node->flags) = flags | NET80211_NODE_F_ASSOC_PENDING;
    if (AP_BSS(vap) != node && node->pmf_enabled && LH(node->associd)) {
        switch (flags & (NET80211_NODE_F_SAE_AUTH_DONE |
                         NET80211_NODE_F_CONNECTED)) {
        case NET80211_NODE_F_CONNECTED: {
            LOG(4, "Assoc req from a client already connected with PMF. Check if it is an attack.");
            int pending = hostap_query_mac_in_list(src, 3);
            if (!node->sa_query_pending) {
                LW(node->sa_query_count) = 0;
                LW(node->sa_query_started_at) = mac_timer();
                (void)hostap_add_in_mac_list(src, 1);
                if (!pending)
                    queue_assoc_reply(node, src, reply);
                else
                    LOG(4, "assoc resp already sent to " MACFMT, MAC(src));
                ap_try_sa_query_process(node);
            } else {
                LOG(4, "Assoc req received before comeback time interval is expired");
                if (!pending)
                    queue_assoc_reply(node, src, reply);
            }
            return;
        }
        case NET80211_NODE_F_SAE_AUTH_DONE |
             NET80211_NODE_F_CONNECTED:
            reset_associated_node(node, vap);
            break;
        }
    }

    const uint8_t *rates = NULL, *xrates = NULL, *ht = NULL, *rsn = NULL;
    const uint8_t *wmm = NULL, *mesh = NULL, *mesh_extra = NULL;
    int vendor_result = 0;

    while (distance32(end, ie) > 1) {
        unsigned n = ie[1];
        if ((int32_t)(n + 1) >= distance32(end, ie))
            return;
        switch (ie[0]) {
        case IEEE80211_ELEMID_RATES:
            rates = ie;
            break;
        case IEEE80211_ELEMID_HTCAP:
            ht = ie;
            break;
        case IEEE80211_ELEMID_RSN:
            if (n <= 62) {
                node->wpa_ie_len = (uint8_t)(n + 2);
                memcpy(node->wpa_ie, ie, n + 2);
            } else {
                node->wpa_ie_len = 0;
                LOG(2, "IEEE80211 ELEMID RSN too big!");
            }
            rsn = ie;
            break;
        case IEEE80211_ELEMID_XRATES:
            xrates = ie;
            break;
        case IEEE80211_ELEMID_BSS_MAX_IDLE:
            if (n > 2)
                LH(node->max_idle_period) = H(ie, 2);
            break;
        case IEEE80211_ELEMID_RSNXE:
            LH(node->assoc_rsnxe_len) = (uint16_t)(n + 2);
            LW(node->assoc_rsnxe_ie) = (uint32_t)(uintptr_t)ie;
            break;
        case IEEE80211_ELEMID_EXTENSION:
            if (n) {
                if (ie[2] != IEEE80211_ELEM_EXT_OWE_DH) {
                    LOG(4, "Unknown extension ID: %d", (int)ie[2]);
                } else if (n > 34) {
                    node->owe_dh_ie_len = (uint8_t)n;
                    LW(node->owe_dh_ie) = (uint32_t)(uintptr_t)ie;
                }
            }
            break;
        case IEEE80211_ELEMID_VENDOR: {
            uint32_t oui = n > 3 ? W(ie, 2) : 0;
            if (n > 3 && oui == 0x01f25000u) {
                if (n <= 62) {
                    node->wpa_ie_len = (uint8_t)(n + 2);
                    memcpy(node->wpa_ie, ie, n + 2);
                } else {
                    LOG(2, "IEEE80211 ELEMID VENDOR too big!");
                }
                break;
            }
            if (n > 3 && oui == 0x2c9a6f50u) {
                LW(node->rsn_selection_ie) = (uint32_t)(uintptr_t)ie;
                break;
            }
            if (n > 5 && oui == 0x02f25000u && ie[6] == 0) {
                wmm = ie;
                break;
            }
            if (W(g_misc_nvs, 8) == 2 && n > 3 && oui == 0x04f25000u) {
                if (n <= 62) {
                    node->wpa_ie_len = (uint8_t)(n + 2);
                    memcpy(node->wpa_ie, ie, n + 2);
                } else {
                    LOG(2, "IEEE80211 ELEMID VENDOR too big!");
                }
                break;
            }
            if (LW(g_ic.vnd_lora_ie[1]) && n > 3 && oui == 0x0734fe18u) {
                ieee80211_setup_lr_rates(node, ie + 7, 0);
                node->phy_lr = 1;
                break;
            }
            if (LW(g_ic.mesh_enabled)) {
                memcpy(scratch, src, 6);
                ++scratch[5];
                if (!MESH(MeshTwo, 8)(ie, scratch)) {
                    if (MESH(MeshOne, 76)(ie)) {
                        node->is_mesh = 1;
                        mesh = ie;
                    } else if (MESH(MeshOne, 104)(ie)) {
                        mesh_extra = ie;
                    }
                }
            } else {
                vendor_notify(3, src, ie, n, rssi, 0, &vendor_result);
            }
            break;
        }
        }
        ie += ie[1] + 2;
    }

    if (LW(g_ic.vnd_ie_cb_with_ret) && vendor_result)
        return;
    if (LW(g_ic.mesh_enabled)) {
        int reason = MESH(MeshTwo, 32)(mesh, src);
        if (reason) {
                if (ieee80211_send_mgmt(
                        node, IEEE80211_FC0_SUBTYPE_DEAUTH,
                        (uint32_t)reason))
                cnx_node_leave(node);
            return;
        }
        W(scratch, 4) = (uint32_t)(uintptr_t)(BYTE_PTR(node, 756));
        W(scratch, 8) = (uint32_t)(uintptr_t)(BYTE_PTR(node, 757));
        W(scratch, 0) = 0;
        MESH(MeshAssoc, 24)(0, src, mesh_extra, scratch);
    }

    node->max_idle_protected_keepalive =
        g_wifi_nvs->ap_authmode ? vap->max_idle_protected_keepalive : 0;
    if (!rates || rates[1] > 15 || (xrates && xrates[1] > 15 - rates[1]))
        return;

    node->chan[1] = 0;
    node->chan[0] = vap->chan[0];
    if (ht) {
        if (ht[1] < (ht[0] == IEEE80211_ELEMID_VENDOR ? 30 : 26))
            return;
        LW(node->flags) |= NET80211_NODE_F_HT;
        ieee80211_ht_node_init(node);
        ieee80211_ht_updatehtcap(node, ht);
    } else {
        if (!node->nonht_counted) {
            node->nonht_counted = 1;
            ++vap->nonht_sta_count;
        }
        ieee80211_update_channel(node->chan);
    }
    update_ht_operation(vap);

    int8_t best = ieee80211_setup_rates(node, rates, xrates, 15);
    if (best < 0)
        return;
    ieee80211_setup_phy_mode(node, ieee80211_is_lr_only(node) ? 0u : ht != NULL);
    if ((LW(g_ic.flags) & 32u) && (uint8_t)best <= 47)
        return;

    if (AP_BSS(vap) != node) {
        if ((LW(vap->flags) & NET80211_VAP_F_WME) && wmm)
            LW(node->flags) |= NET80211_NODE_F_QOS;
        else
            LW(node->flags) &= ~NET80211_NODE_F_QOS;
    }
    cnx_rc_update_rssi(node, rssi, 2);

    struct wifi_nvs *nvs = g_wifi_nvs;
    if (nvs->ap_authmode == WIFI_AUTH_OWE && nvs->ap_owe_enabled) {
        if (!rsn) {
            LOG(1, "No rsn ie in assoc request");
            return;
        }
        if (LW(node->owe_dh_ie) && node->owe_dh_ie_len)
            LOG(4, "Found DHIE of len %d", (int)node->owe_dh_ie_len);
        else
            LOG(1, "No Diffie-Hellman param found in assoc request");
    }
    cnx_node_join(node, reply);
}

static void recv_disconnect(struct net80211_node *node, struct net80211_vap *vap, struct net80211_ebuf *rx,
                            uint8_t *frame, uint8_t *body, uint8_t *end,
                            const uint8_t *mac)
{
    unsigned pmf = 0;

    ++g_hmac_cnt[36];
    if (LW(vap->state) != NET80211_S_RUN ||
        memcmp(frame + offsetof(struct net80211_frame, addr1), mac, 6) != 0)
        return;

    if ((uint8_t *)vap == PTR(&g_ic.ap_vif, 0)) {
        pmf = node->pmf_enabled;
        if (pmf) {
            if (!(LW(node->flags) & NET80211_NODE_F_CONNECTED)) {
                pmf = 0;
            } else {
                if (!(frame[offsetof(struct net80211_frame, fc1)] &
                      IEEE80211_FC1_PROTECTED)) {
                    LOG(4, "ap recv unprotected deauth/disassoc from :" MACFMT ". dropping",
                        MAC(node->macaddr));
                    return;
                }
                if (ieee80211_ccmp_decrypt(rx, NODE_KEY(node)))
                    return;
                body = PTR(&((struct net80211_lldesc *)PTR(&rx->desc, 0))->buf, 0);
                end = body + LH(rx->len);
            }
        }
    }

    if (distance32(end, body) <= 1)
        return;
    unsigned reason = H(body, 0);
    LOG(4, "ap recv deauth/disassoc from sta " MACFMT ", reason:%d", MAC(node->macaddr), reason);
    LH(node->leave_reason) = (uint16_t)reason;
    cnx_node_leave(node);
    if (pmf && g_ic.sigma_mode) {
        struct net80211_node *bss = cnx_node_search(ieee80211_ethbroadcast);
        ieee80211_send_deauth_no_bss(
            bss, frame + offsetof(struct net80211_frame, addr2), 6);
    }
}

static void recv_action(struct net80211_node *node, struct net80211_vap *vap, struct net80211_ebuf *rx,
                        uint8_t *frame, uint8_t *body, uint8_t *end)
{
    ++g_hmac_cnt[37];
    if (frame[offsetof(struct net80211_frame, fc1)] &
        IEEE80211_FC1_PROTECTED) {
        uint8_t *key = get_iav_key(
            frame + offsetof(struct net80211_frame, addr2));
        if (!(frame[offsetof(struct net80211_frame, fc1)] &
              IEEE80211_FC1_DIR_MASK) &&
            key && key[185] == (body[3] >> 6)) {
            if (ic_is_mgmt_hwdecr_enabled(PTR(&g_ic.sta_vif, 0) != (uint8_t *)vap)) {
                uint32_t head = W(ccmp, 4);
                LW(((struct net80211_lldesc *)PTR(&rx->desc, 0))->buf) = (uint32_t)(uintptr_t)(body + head);
                LH(rx->len) = (uint16_t)(LH(rx->len) - (W(ccmp, 8) + head));
            } else if (ieee80211_decrypt_espnow_pkt(rx)) {
                return;
            }
        } else {
            if (!node->pmf_enabled ||
                !(LW(node->flags) & NET80211_NODE_F_CONNECTED))
                return;
            if (ieee80211_ccmp_decrypt(rx, NODE_KEY(node)))
                return;
        }
        body = PTR(&((struct net80211_lldesc *)PTR(&rx->desc, 0))->buf, 0);
        end = body + LH(rx->len);
    } else {
        unsigned category = body[0];
        if (ieee80211_is_action_category_robust((int)category) &&
            (AP_BSS(vap) == node || node->pmf_enabled)) {
            LOG(4, "AP: Rejecting action frame from " MACFMT " - category=%d is robust, PMF enabled, but frame not WEP protected",
                MAC(frame + offsetof(struct net80211_frame, addr2)), category);
            return;
        }
    }

    if (offchan_in_progress() &&
        !offchan_recv_action(frame, body, (uint32_t)distance32(end, body),
                             PTR(&rx->rx_metadata, 0)
                                 [offsetof(struct net80211_rx_metadata,
                                           channel)]))
        return;
    ieee80211_recv_action(node, frame, body, end);
}

void hostap_recv_mgmt(struct net80211_node *node, struct net80211_ebuf *rx, uint32_t subtype,
                      int rssi, uint32_t rxarg)
{
    struct net80211_vap *vap;
    _Alignas(4) uint8_t mac[6];
    _Alignas(4) uint8_t scratch[172];

    if (!node || !(vap = (struct net80211_vap *)PTR(&node->vap, 0))) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_hostap.c", 2635);
        for (;;)
            ;
    }

    (void)wifi_get_macaddr(PTR(&g_ic.sta_vif, 0) != (uint8_t *)vap, mac);
    uint8_t *metadata = PTR(&rx->ctrl, 0);
    unsigned len = LH(rx->len);
    LW(node->rx_timestamp) =
        W(metadata, offsetof(struct net80211_rx_metadata, timestamp));
    uint8_t *frame = PTR(&((struct net80211_lldesc *)PTR(&rx->desc, 0))->buf, 0);
    uint8_t *body = frame + sizeof(struct net80211_frame);
    uint8_t *end = body + len;

    switch (subtype) {
    case IEEE80211_FC0_SUBTYPE_ASSOC_REQ:
    case IEEE80211_FC0_SUBTYPE_REASSOC_REQ:
        recv_assoc(node, vap, frame, len, end, mac,
                   subtype == IEEE80211_FC0_SUBTYPE_REASSOC_REQ,
                   rssi, scratch);
        break;
    case IEEE80211_FC0_SUBTYPE_PROBE_REQ:
        recv_probe(vap, frame, body, end, rssi, scratch);
        break;
    case IEEE80211_FC0_SUBTYPE_PROBE_RESP:
        if (LW(g_ic.flags) & 128u)
            ieee80211_parse_beacon(node, rx, scratch, 1, rssi);
        break;
    case IEEE80211_FC0_SUBTYPE_BEACON:
        ieee80211_parse_beacon(node, rx, scratch, 0, rssi);
        break;
    case IEEE80211_FC0_SUBTYPE_DISASSOC:
    case IEEE80211_FC0_SUBTYPE_DEAUTH:
        recv_disconnect(node, vap, rx, frame, body, end, mac);
        break;
    case IEEE80211_FC0_SUBTYPE_AUTH:
        recv_auth(vap, frame, len, end, mac, rssi, rxarg, scratch);
        break;
    case IEEE80211_FC0_SUBTYPE_ACTION:
        recv_action(node, vap, rx, frame, body, end);
        break;
    }
}
