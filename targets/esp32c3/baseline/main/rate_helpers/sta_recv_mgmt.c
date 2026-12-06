/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/action.h"
#include "net80211/chm.h"
#include "net80211/crypto.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/input.h"
#include "net80211/node.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

extern uint8_t g_hmac_cnt[];
/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t sta_recv_mgmt_scan_bytes[] __asm__("gScanStruct");
extern uint8_t *sta_recv_mgmt_scan_ptr __asm__("g_scan");
extern uint8_t g_mesh_is_root;
extern uint8_t ccmp[];
extern const uint8_t ieee80211_ethbroadcast[6];

/* These slots are addressed relative to the symbol itself, not its contents. */
extern uint8_t mesh_quick_slots[] __asm__("esp_mesh_quick_funcs");

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void update_cs_thres(int8_t);
extern int ieee80211_parse_beacon(void *, void *, void *, uint32_t, int32_t);
extern int ieee80211_sta_is_connected(void);
extern int scan_parse_beacon(void *, void *, uint32_t);
extern void cnx_beacon_timeout_process(void);
extern void wifi_disconnect_process(uint32_t);
extern void wifi_mesh_event_post(uint32_t, void *, uint32_t);
extern int sta_rx_csa(struct net80211_vap *, const uint8_t *);
extern void ic_update_sta_tsf(uint32_t, uint32_t, uint32_t);
extern void pm_on_probe_resp_rx(uint32_t, uint32_t, uint32_t, uint32_t);
extern void pm_send_probe_stop(void);
extern void sta_auth_shared(void *, void *, const uint8_t *, const uint8_t *,
                            int32_t, uint32_t, uint32_t, uint32_t);
extern void sta_auth_open(void *, void *, int32_t, uint32_t, uint32_t, uint32_t);
extern void sta_auth_ft(void *, void *, int32_t, uint32_t, uint32_t, uint32_t);
extern void sta_auth_sae(void *, const uint8_t *, uint32_t, uint32_t, uint32_t);
extern int sta_recv_assoc(void *, const uint8_t *, const uint8_t *, uint32_t,
                          int32_t);
extern int ieee80211_ccmp_decrypt(void *, void *);
extern void ieee80211_sta_new_state(struct ieee80211com *, uint32_t, uint32_t);
extern void sta_try_sa_query_process(void);
extern void *get_iav_key(const uint8_t *);
extern int ieee80211_decrypt_espnow_pkt(void *);
extern int ieee80211_is_action_category_robust(int);
extern int offchan_in_progress(void);
extern int offchan_recv_action(void *, const uint8_t *, uint32_t, uint32_t);
extern int ieee80211_parse_action(const struct net80211_node *, const struct net80211_frame *,
                                  const uint8_t *, const uint8_t *);
extern void ieee80211_recv_action(void *, void *, const uint8_t *,
                                  const uint8_t *);

extern int32_t rssi_saved[2];
extern uint8_t in_rssi_adjust;
extern uint8_t rssi_index;

typedef int (*mgmt_cb_t)(uint32_t, const uint8_t *, uint32_t, const uint8_t *,
                         int32_t, uint32_t, uint32_t, uint32_t);
typedef void (*mesh_update_t)(const uint8_t *, uint32_t);
typedef void (*mesh_beacon_t)(int, const uint8_t *, const uint8_t *, int32_t,
                              void *, void *);
typedef uint32_t (*mesh_interval_t)(void);

#define SCAN_ADDR(member) \
    (sta_recv_mgmt_scan_bytes + offsetof(struct net80211_scan, member))

static inline uint16_t rd16(const void *p)
{
    uint16_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline uint32_t rd32(const void *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline uint8_t *rdptr(const void *p)
{
    uint8_t *v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline void wr16(void *p, uint16_t v)
{
    memcpy(p, &v, sizeof v);
}

static inline void wrptr(void *p, uint8_t *v)
{
    memcpy(p, &v, sizeof v);
}

/* wpa_funcs.wpa_sta_rx_mgmt of the registered supplicant. */
static inline mgmt_cb_t mgmt_callback(void)
{
    mgmt_cb_t cb;
    memcpy(&cb, &((struct wpa_funcs *)rdptr(&g_ic.wpa_cb))->wpa_sta_rx_mgmt, sizeof cb);
    return cb;
}

static inline uint8_t rx_channel(const struct net80211_ebuf *rx)
{
    return ((const uint8_t *)rdptr(&rx->rx_metadata))
        [offsetof(struct net80211_rx_metadata, channel)];
}

static inline uint8_t *node_key(const struct net80211_node *node)
{
    return rdptr(&g_ic.keys[node->key_index]);
}

/* Coexistence event that an association or authentication reply releases. */
#define COEX_EVENT_CONNECT 40

void sta_recv_mgmt(struct net80211_vap *sta, struct net80211_ebuf *rx, uint32_t subtype,
                   int32_t rssi, uint32_t auth_arg)
{
    struct net80211_node *node = (struct net80211_node *)rdptr(&sta->bss);
    uint8_t mac[sizeof node->macaddr];

    wifi_get_macaddr(WIFI_IF_STA, mac);

    struct net80211_lldesc *desc = (struct net80211_lldesc *)rdptr(&rx->desc);
    uint32_t len = rd16(&rx->len);
    uint8_t *hdr = rdptr(&desc->buf);
    uint8_t *body = hdr + sizeof(struct net80211_frame);

    switch (subtype) {
    case IEEE80211_FC0_SUBTYPE_ASSOC_RESP:
    case IEEE80211_FC0_SUBTYPE_REASSOC_RESP: {
        ++g_hmac_cnt[14];
        if (rd32(&sta->state) != NET80211_S_ASSOC)
            return;
        g_osi_funcs_p->_coex_wifi_release(COEX_EVENT_CONNECT);
        if (len < sizeof(struct net80211_assoc_resp_body))
            return;

        wifi_log(1, 4, 4, "recv assoc: type=0x%x", subtype);
        int result = sta_recv_assoc(node, hdr, body + len, subtype, rssi);
        mgmt_cb_t cb = mgmt_callback();
        uint32_t index = subtype >> 4;
        if (cb && (rd32(&g_ic.mgmt_frame_type_mask) & (UINT32_C(1) << index)) && !result)
            cb(index, body, len, hdr + offsetof(struct net80211_frame, addr2), (int8_t)rssi, rx_channel(rx), 0, 0);
        return;
    }

    case IEEE80211_FC0_SUBTYPE_PROBE_RESP:
    case IEEE80211_FC0_SUBTYPE_BEACON: {
        uint32_t probe = subtype == IEEE80211_FC0_SUBTYPE_PROBE_RESP;
        _Alignas(4) uint8_t info[160];
        _Alignas(4) uint8_t scratch[24];
        memset(info, 0, sizeof info);

        struct net80211_node *current = (struct net80211_node *)rdptr(&sta->bss);
        wr16(g_hmac_cnt + 12, (uint16_t)(rd16(g_hmac_cnt + 12) + 1));

        if (current && !memcmp(hdr + offsetof(struct net80211_frame, addr2),
                               current->macaddr, sizeof current->macaddr) &&
            !probe) {
            if (!(*SCAN_ADDR(ss_state) & NET80211_SCAN_SS_RUNNING) &&
                g_ic.dynamic_cs_enabled)
                update_cs_thres((int8_t)rssi);

            if (!in_rssi_adjust) {
                if (rssi >= -24)
                    in_rssi_adjust = 1;
            } else if (rssi < -45 &&
                       rssi_saved[0] < -45 && rssi_saved[1] < -45) {
                in_rssi_adjust = 0;
            }

            uint8_t index = rssi_index;
            rssi_saved[index] = rssi;
            rssi_index = (uint8_t)((index + 1) & 1);
        }

        /* Node byte +0x2f6 latches the first beacon/probe response seen from
           the BSS in a no-DS frame; its consumer is not yet recovered. */
        if (node &&
            !(hdr[offsetof(struct net80211_frame, fc1)] &
              IEEE80211_FC1_DIR_MASK) &&
            !memcmp(hdr + offsetof(struct net80211_frame, addr3),
                    node->macaddr, sizeof node->macaddr) &&
            !node->reserved_2f4[2])
            node->reserved_2f4[2] = 1;

        if (ieee80211_parse_beacon(rdptr(&sta->bcast_node), rx, info, probe, rssi))
            return;

        if (rd32(&g_ic.mesh_enabled) && !rd32(info + 84) &&
            ieee80211_sta_is_connected() &&
            memcmp(rdptr(info),
                   ((struct net80211_node *)rdptr(&sta->bss))->macaddr,
                   sizeof node->macaddr))
            return;

        if (ieee80211_sta_is_connected()) {
            uint8_t channel = info[NET80211_PROFILE_OFFSET(channel)];
            if ((uint8_t)(channel - 1) <= 12 &&
                g_chm->home_chan[0] != channel && g_ic.csa_in_progress != 1 &&
                (!(*SCAN_ADDR(ss_state) & NET80211_SCAN_SS_RUNNING) ||
                 (rd32(sta_recv_mgmt_scan_ptr +
                       offsetof(struct net80211_scan, type)) &
                  NET80211_SCAN_T_DES_CHAN)) &&
                rd32(&g_ic.mesh_enabled)) {
                if (g_mesh_is_root) {
                    wifi_disconnect_process(0);
                    return;
                }
                /* The original initializes only the first event byte. */
                scratch[8] = 1;
                wifi_mesh_event_post(65, scratch + 8, 6);
            }
        }

        if (scan_parse_beacon(rx, info, probe) == -1) {
            uint8_t channel = rx_channel(rx);
            if (!ieee80211_sta_is_connected() || g_chm->home_chan[0] != channel ||
                memcmp(rdptr(info), node->macaddr, sizeof node->macaddr))
                return;

            uint32_t elapsed =
                               rd32(rdptr(&rx->rx_metadata) +
                                    offsetof(struct net80211_rx_metadata,
                                             timestamp)) -
                               rd32(&node->local_tsf);
            if (elapsed <= rd16(&sta->inactive_time) * UINT32_C(1000000) ||
                ((struct net80211_vap *)rdptr(&g_ic.sta_vif))->probe_recovery)
                return;

            wifi_log(1, 32, 4, "Sending beacon timeout, due to possible change in ap config %d", 0u);
            g_osi_funcs_p->_timer_disarm(sta->beacon_timer);
            g_osi_funcs_p->_timer_done(sta->beacon_timer);
            cnx_beacon_timeout_process();
            return;
        }

        if (rd32(&g_ic.mesh_enabled)) {
            int connected = ieee80211_sta_is_connected();
            const uint8_t *peer = 0;
            if (connected) {
                current = (struct net80211_node *)rdptr(&sta->bss);
                const uint8_t *bssid = rdptr(info);
                peer = current->macaddr;
                if (!memcmp(bssid, peer, sizeof current->macaddr)) {
                    mesh_update_t update;
                    memcpy(&update, mesh_quick_slots + 20, sizeof update);
                    rssi = current->rssi;
                    update(bssid, rd32(info + 104));
                }
            }

            mesh_beacon_t beacon;
            memcpy(&beacon, mesh_quick_slots, sizeof beacon);
            memcpy(scratch, info + 84, 4);
            memcpy(scratch + 4, info + 104, 4);
            memcpy(scratch + 8, info + 88, 16);
            beacon(connected, rdptr(info), peer, rssi, scratch, scratch + 8);
        }

        if (!rdptr(&sta->bss) || rd32(&sta->state) != NET80211_S_RUN)
            return;

        uint32_t mesh = rd32(&g_ic.mesh_enabled);
        if (mesh && (memcmp(rdptr(info), node->macaddr,
                            sizeof node->macaddr) ||
                     (!g_mesh_is_root && !rd32(info + 84))))
            return;

        const uint8_t *csa =
            rdptr(info + NET80211_PROFILE_OFFSET(csa_ie));
        if (csa && !probe &&
            !memcmp(hdr + offsetof(struct net80211_frame, addr3),
                    node->macaddr, sizeof node->macaddr)) {
            if (mesh && g_mesh_is_root) {
                uint8_t count;
                wr16(scratch + 8, 0);
                scratch[10] = 0;
                scratch[11] = csa[3];
                count = csa[4];
                scratch[12] = count < 15 ? 15 : count;
                csa = scratch + 8;
            }
            sta_rx_csa(sta, csa);
        }

        /* Node byte +0xa bit 2 also gates ieee80211_set_max_rate()'s update. */
        if (!(((struct net80211_node *)rdptr(&sta->bss))->reserved_00a[0] & 4) ||
            memcmp(rdptr(info), node->macaddr, sizeof node->macaddr))
            return;

        if (((struct net80211_vap *)rdptr(&g_ic.sta_vif))->probe_recovery) {
            if (probe) {
                ic_update_sta_tsf(rd32(&node->local_tsf),
                                  rd32(&node->bss_tsf[0]),
                                  rd32(&node->bss_tsf[1]));
                pm_on_probe_resp_rx(rd16(&node->intval),
                                    rd32(&node->local_tsf),
                                    rd32(&node->bss_tsf[0]),
                                    rd32(&node->bss_tsf[1]));
            }
            ((struct net80211_vap *)rdptr(&g_ic.sta_vif))->probe_recovery = 0;
            pm_send_probe_stop();
        }

        /* Keep the beacon interval within 100..60000 TU. */
        current = (struct net80211_node *)rdptr(&sta->bss);
        if ((uint16_t)(rd16(&current->intval) - 100) > 59900u)
            wr16(&current->intval, 100);

        g_osi_funcs_p->_timer_disarm(sta->beacon_timer);
        uint32_t delay;
        if (rd32(&g_ic.mesh_enabled)) {
            if (g_mesh_is_root) {
                uint32_t interval = rd16(&((struct net80211_node *)rdptr(&sta->bss))->intval) * 150u;
                delay = rd16(&sta->inactive_time) * 1000u;
                if (interval > delay)
                    delay = interval;
            } else {
                mesh_interval_t interval;
                memcpy(&interval, mesh_quick_slots + 40, sizeof interval);
                delay = interval() * 1000u;
            }
        } else {
            delay = rd16(&sta->inactive_time) * 1000u;
        }

        g_osi_funcs_p->_timer_arm(sta->beacon_timer, delay, 0);
        return;
    }

    case IEEE80211_FC0_SUBTYPE_AUTH: {
        ++g_hmac_cnt[15];
        if (rd32(&sta->state) != NET80211_S_AUTH) {
            wifi_log(1, 4, 4, "not auth state, ignore");
            return;
        }
        if (len < sizeof(struct net80211_auth_body))
            return;

        uint32_t algorithm = rd16(
            body + offsetof(struct net80211_auth_body, algorithm));
        uint32_t sequence = rd16(
            body + offsetof(struct net80211_auth_body, sequence));
        uint32_t status = rd16(
            body + offsetof(struct net80211_auth_body, status));
        g_osi_funcs_p->_coex_wifi_release(COEX_EVENT_CONNECT);
        wifi_log(1, 4, 4, "recv auth: seq=%d, status=%d, algo=%d",
                 sequence, status, algorithm);

        uint32_t expected = rd16(&node->auth_algorithm);
        if (expected != algorithm) {
            if (expected || algorithm != 1 || g_ic.sta_security.dot11_authmode != 1) {
                wifi_log(1, 4, 4, "Dropping received auth with algo %d, expected algo %d",
                         (int)algorithm, (int)expected);
                return;
            }
            wifi_log(1, 4, 4, "Received auth with algo %d, expected algo %d, dot11_authmode %d",
                     1u, 0u, 1u);
        }

        mgmt_cb_t cb = mgmt_callback();
        if (cb && (rd32(&g_ic.mgmt_frame_type_mask) & (UINT32_C(1) << (IEEE80211_FC0_SUBTYPE_AUTH >> 4))))
            cb(IEEE80211_FC0_SUBTYPE_AUTH >> 4, body, len, hdr + offsetof(struct net80211_frame, addr2), (int8_t)rssi, rx_channel(rx), 0, 0);

        switch (algorithm) {
        case IEEE80211_AUTH_ALG_OPEN:
            sta_auth_open(node, hdr, rssi, auth_arg, sequence, status);
            break;
        case IEEE80211_AUTH_ALG_SHARED:
            sta_auth_shared(node, hdr,
                            body + sizeof(struct net80211_auth_body),
                            body + len, rssi,
                            auth_arg, sequence, status);
            break;
        case IEEE80211_AUTH_ALG_FT:
            sta_auth_ft(node, hdr, rssi, auth_arg, sequence, status);
            break;
        case IEEE80211_AUTH_ALG_SAE:
            if ((hdr[offsetof(struct net80211_frame, fc1)] &
                 IEEE80211_FC1_RETRY) &&
                g_ic.sta_security.sae_seq == sequence)
                wifi_log(1, 4, 4, "Drop duplicate SAE auth: seq=%d", sequence);
            else
                sta_auth_sae(node,
                             body + sizeof(struct net80211_auth_body),
                             len - sizeof(struct net80211_auth_body),
                             sequence, status);
            break;
        }
        return;
    }

    case IEEE80211_FC0_SUBTYPE_DISASSOC:
    case IEEE80211_FC0_SUBTYPE_DEAUTH: {
        ++g_hmac_cnt[16];
        uint32_t state = rd32(&sta->state);
        if (state != NET80211_S_RUN && state - NET80211_S_AUTH > 1u)
            return;

        if (subtype == IEEE80211_FC0_SUBTYPE_DISASSOC &&
            memcmp(hdr + offsetof(struct net80211_frame, addr1), mac,
                   sizeof mac) &&
            memcmp(hdr + offsetof(struct net80211_frame, addr1),
                   ieee80211_ethbroadcast, sizeof ieee80211_ethbroadcast))
            return;

        unsigned protected_frame =
            hdr[offsetof(struct net80211_frame, fc1)] &
            IEEE80211_FC1_PROTECTED;
        if (rd16(&g_ic.sta_security.pmf_config) && (rd32(&((struct net80211_node *)rdptr(&sta->bss))->flags) & NET80211_NODE_F_CONNECTED)) {
            if (protected_frame) {
                if (ieee80211_ccmp_decrypt(rx, node_key(node)))
                    return;
                desc = (struct net80211_lldesc *)rdptr(&rx->desc);
                len = rd16(&rx->len);
                body = rdptr(&desc->buf);
            } else if (!(hdr[offsetof(struct net80211_frame, addr1)] & 1)) {
                if (len >= 2) {
                    uint32_t reason = rd16(body);
                    if (subtype == IEEE80211_FC0_SUBTYPE_DISASSOC)
                        wifi_log(1, 4, 4, "recv unprotected disassoc: reason=%d", (int)reason);
                    else
                        wifi_log(1, 4, 4, "recv unprotected deauth, reason=0x%x", reason);
                    if ((uint16_t)(reason - 6) <= 1 && !node->sa_query_pending)
                        sta_try_sa_query_process();
                }
                return;
            }
        } else if (subtype == IEEE80211_FC0_SUBTYPE_DISASSOC && protected_frame) {
            wifi_log(1, 4, 4, "Rxd protected Disassoc without PMF, drop it\n");
            return;
        }

        if (len >= 2) {
            uint32_t reason = rd16(body);
            if (subtype == IEEE80211_FC0_SUBTYPE_DISASSOC)
                wifi_log(1, 4, 4, "recv disassoc: reason=%d", (int)reason);
            else
                wifi_log(1, 4, 4, "recv deauth, reason=0x%x", reason);
            ieee80211_sta_new_state(&g_ic, NET80211_S_INIT, (reason << 8) | subtype);
        }
        return;
    }

    case IEEE80211_FC0_SUBTYPE_ACTION: {
        ++g_hmac_cnt[17];
        unsigned protected_frame =
            hdr[offsetof(struct net80211_frame, fc1)] &
            IEEE80211_FC1_PROTECTED;
        unsigned keys_active = rd16(&g_ic.sta_security.pmf_config);

        if (protected_frame && keys_active) {
            uint8_t *iav = get_iav_key(hdr + offsetof(struct net80211_frame, addr2));
            int result;
            if (!(hdr[offsetof(struct net80211_frame, fc1)] &
                  IEEE80211_FC1_DIR_MASK) &&
                iav &&
                iav[185] ==
                    (body[offsetof(struct net80211_ccmp_header, key_id)] >>
                     IEEE80211_KEYID_INDEX_SHIFT)) {
                result = ieee80211_decrypt_espnow_pkt(rx);
            } else {
                if (!node)
                    return;
                result = ieee80211_ccmp_decrypt(rx, node_key(node));
            }
            if (result)
                return;

            desc = (struct net80211_lldesc *)rdptr(&rx->desc);
            len = rd16(&rx->len);
            body = rdptr(&desc->buf);
        } else {
            if (protected_frame) {
                uint32_t prefix = rd32(ccmp + 4);
                uint32_t suffix = rd32(ccmp + 8);
                body += prefix;
                len = (uint16_t)(len - prefix - suffix);
                wrptr(&desc->buf, body);
                wr16(&rx->len, (uint16_t)len);
            } else {
                void *iav = get_iav_key(hdr + offsetof(struct net80211_frame, addr2));
                if (!(hdr[offsetof(struct net80211_frame, fc1)] &
                      IEEE80211_FC1_DIR_MASK) &&
                    memcmp(hdr + offsetof(struct net80211_frame, addr1),
                           ieee80211_ethbroadcast,
                           sizeof ieee80211_ethbroadcast) && iav)
                    return;
            }

            if (ieee80211_is_action_category_robust(body[0]) &&
                rd16(&g_ic.sta_security.pmf_config))
                return;
        }

        mgmt_cb_t cb = mgmt_callback();
        if (cb && (rd32(&g_ic.mgmt_frame_type_mask) & (UINT32_C(1) << (IEEE80211_FC0_SUBTYPE_ACTION >> 4))) &&
            (rd32(&g_ic.mgmt_frame_subtype_mask) & (UINT32_C(1) << (body[0] & 31))) &&
            !cb(IEEE80211_FC0_SUBTYPE_ACTION >> 4, body, len, hdr + offsetof(struct net80211_frame, addr2), (int8_t)rssi, rx_channel(rx), 0, 0))
            return;

        if (offchan_in_progress() &&
            !offchan_recv_action(hdr, body, len, rx_channel(rx)))
            return;

        uint8_t category = body[0];
        /* Vendor-specific (protected 126, 127) and Public action 33 are
           accepted from any sender, through the broadcast node. */
        if (category == 126 || category == IEEE80211_ACTION_CAT_VENDOR ||
            (category == IEEE80211_ACTION_CAT_PUBLIC && body[1] == 33)) {
            if (!node)
                node = (struct net80211_node *)rdptr(&sta->bcast_node);
            if (!node)
                return;
        } else if (!node || rd32(&sta->state) != NET80211_S_RUN) {
            return;
        }

        if (!ieee80211_parse_action(node, (struct net80211_frame *)hdr, body, body + len))
            ieee80211_recv_action(node, hdr, body, body + len);
        return;
    }

    default:
        wifi_log(1, 4, 4, "recv other mgmt packet type=0x%x, discard", subtype);
        return;
    }
}

#undef SCAN_ADDR
