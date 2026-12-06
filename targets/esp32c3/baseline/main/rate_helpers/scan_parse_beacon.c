/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * scan_parse_beacon (ieee80211_scan.o): handle a beacon or probe response
 * received while scanning or connected.
 *
 * Retail ABI: a0 RX descriptor, a1 parsed-IE record (ieee80211_parse_beacon
 * output), a2 flag (non-zero for a probe response; forwarded unchanged to
 * scan_profile_check() and cnx_update_bss_more()). Returns 0, or -1 when the
 * frame is dropped.
 *
 * RX descriptor: +4 ebuf (its word 1 is the 802.11 frame), +16 RX control
 * (byte 0 RSSI, bit 31 of word 7 the RX flag), +22 body length, +24 a
 * halfword kept in the scan result, +44 the channel record (byte 8 channel,
 * word 1 copied to the BSS node).
 *
 * The function
 *   1. drops frames whose DS channel is out of the regulatory range or differs
 *      from the RX channel, and on a passive-only channel may send one probe
 *      request per channel when the station supports hidden-AP auto connect;
 *   2. recognises an OWE transition pair (the open BSS advertising the OWE
 *      BSS, or the hidden OWE BSS advertising the open one) and records it in
 *      sta_get_owe_data();
 *   3. queues a scan result (scan_add_ssid) for wildcard/specific SSID/BSSID
 *      scans and records matches in the scan history;
 *   4. forwards the frame to WPS and to the supplicant's management handler;
 *   5. for the configured SSID/BSSID, checks the security policy and creates
 *      or refreshes the connection-manager BSS node.
 *
 * Supported domain: g_ic.sta_vif and g_ic.wpa_cb are non-NULL (both are
 * dereferenced without a check), chm_get_chan_info() of the RX channel is
 * non-NULL (retail logs and hangs otherwise), element pointers are in-frame.
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/frame.h"
#include "net80211/input.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"
#include "net80211/wpa_funcs.h"

extern uint8_t *scan_parse_beacon_nvs __asm__("g_wifi_nvs");
extern uint8_t *g_misc_nvs;
extern uint8_t *g_chm;
extern uint8_t g_mesh_is_root;
extern uint8_t g_authmode_incompatible;
extern uint8_t g_in_blacklist_scanned_again;
/*
 * .bss.passive_scan_send_probereq (8 bytes, file-local in retail; defined by ieee80211_scan_data.c
 * and cleared by scan_start()): its first halfword has a bit per channel (passive_channel_bit) for
 * which a probe request was already sent.
 */
extern uint8_t passive_scan_send_probereq[8];
typedef uint16_t probe_bits_t __attribute__((__may_alias__, __aligned__(2)));
#define PASSIVE_PROBE_BITS (*(probe_bits_t *)passive_scan_send_probereq)

extern void wifi_log(int module, int level, int tag, const char *format, ...);
extern uint8_t *sta_get_owe_data(void);
extern int scan_check_hidden(const uint8_t *element);
extern void *chm_get_chan_info(uint8_t channel);
extern int ieee80211_regdomain_chan_in_range(uint8_t channel);
extern int sta_support_auto_mode_connect_passive_channel_hidden_ap(void);
extern int ieee80211_regdomain_is_active_scan(uint8_t channel);
extern int scan_send_probe(void);
extern const char *wifi_sta_get_prof_password(void);
extern int scan_owe_trans_bssid_valid(const uint8_t *transition_bssid, const uint8_t *bssid);
extern uint8_t *cnx_rc_search(const uint8_t *bssid);
extern uint8_t *chm_get_current_channel(void);
extern int check_bss_queue(const uint8_t *bssid);
extern void scan_add_ssid(const uint8_t *frame, const uint8_t *parsed, int rssi, int rx_info, uint32_t rx_flag,
                          uint32_t ftm_responder);
extern void scan_add_ssid_do(struct net80211_scan_bss *e, const uint8_t *frame, const uint8_t *parsed, int rssi,
                             int rx_info, uint32_t rx_flag);
extern int scan_parse_owe_opclass_chan(const uint8_t *ie, uint8_t *opclass, uint8_t *channel);
extern int scan_parse_ht2040_coex(const uint8_t *parsed);
extern int scan_fill_wps_scan_ie(const uint8_t *parsed, uint8_t *out);
extern int scan_profile_check(const uint8_t *frame, const uint8_t *parsed, uint32_t flag, uint32_t transition);
extern int scan_update_scan_history(const char *ssid, uint8_t channel, uint32_t len, uint8_t ftm_responder);
extern int owe_trans_data_del(void);
extern uint8_t *cnx_bss_alloc(const uint8_t *bssid, int rssi, uint8_t phy);
extern void cnx_bss_init(uint8_t *node, uint8_t *vif);
extern void cnx_rc_update_rssi(uint8_t *node, int rssi, int weight);
extern void cnx_rc_update_state_metric(uint8_t *node, int metric, int update);
extern void cnx_rc_update_age(uint8_t *node, int age, int update);
extern void cnx_update_bss(uint8_t *node, const uint8_t *parsed, const uint8_t *frame);
extern void ieee80211_amsdu_negotiate(uint8_t *node, uint8_t amsdu, uint8_t spp);
extern void cnx_update_bss_more(uint8_t *node, const uint8_t *parsed, uint32_t flag);
extern int cnx_add_rc(uint8_t *node);
extern int wifi_mesh_event_post(int event, void *data, int len);
extern uint64_t hal_get_tsf_time(int interface);
extern int wifi_event_post(int event, void *data, int len);

typedef void (*wps_scan_cb_t)(uint8_t *wps_info);

#define PARSED_CHANNEL NET80211_PROFILE_OFFSET(channel)
#define PARSED_CAPINFO NET80211_PROFILE_OFFSET(capinfo)
#define PARSED_TIM NET80211_PROFILE_OFFSET(tim_ie)
#define PARSED_SSID NET80211_PROFILE_OFFSET(ssid_ie)
#define PARSED_WPA NET80211_PROFILE_OFFSET(wpa_ie)
#define PARSED_RSN NET80211_PROFILE_OFFSET(rsn_ie)
#define PARSED_MESH NET80211_PROFILE_OFFSET(mesh_ie)
#define PARSED_112 NET80211_PROFILE_OFFSET(vendor_0734fe18)
#define PARSED_EXT_CAP NET80211_PROFILE_OFFSET(ext_cap_ie)
#define PARSED_PHY NET80211_PROFILE_OFFSET(authmode)
#define PARSED_AMSDU NET80211_PROFILE_OFFSET(spp_amsdu_capable)
#define PARSED_SPP NET80211_PROFILE_OFFSET(spp_amsdu_required)
#define PARSED_OWE NET80211_PROFILE_OFFSET(owe_transition_ie)
#define PARSED_RSNXE NET80211_PROFILE_OFFSET(rsnxe_ie)
#define PARSED_RSN_OVERRIDE NET80211_PROFILE_OFFSET(rsn_override_ie)
#define PARSED_RSN_OVERRIDE_2 NET80211_PROFILE_OFFSET(rsn_override_2_ie)

#define NVS(field) offsetof(struct wifi_nvs, field)
#define NODE(field) offsetof(struct net80211_node, field)
#define VIF(field) offsetof(struct net80211_vap, field)
#define IC(field) offsetof(struct ieee80211com, field)
#define EBUF(field) offsetof(struct net80211_ebuf, field)
#define RX_CONTROL(field) offsetof(struct net80211_rx_control, field)
#define RX_METADATA(field) offsetof(struct net80211_rx_metadata, field)

/* sta_get_owe_data() record. */
enum {
    OWE_SSID_LEN = offsetof(struct wifi_owe_transition_data, owe_ssid_len),
    OWE_SSID = offsetof(struct wifi_owe_transition_data, owe_ssid),
    OWE_OPEN_SSID = offsetof(struct wifi_owe_transition_data, open_ssid_len),
    OWE_OPEN_BSSID = offsetof(struct wifi_owe_transition_data, open_bssid),
    OWE_BSSID = offsetof(struct wifi_owe_transition_data, owe_bssid),
    OWE_OPEN_CHANNEL = offsetof(struct wifi_owe_transition_data, open_channel),
    OWE_CHANNEL = offsetof(struct wifi_owe_transition_data, owe_channel),
};

/* OWE transition element: 221, len, OUI+type (4), BSSID (6), SSID len, SSID, [opclass, channel]. */
enum { OWE_IE_BSSID = 6, OWE_IE_SSID_LEN = 12, OWE_IE_SSID = 13 };

/* Two node bytes still lack independent semantic evidence. */
enum { NODE_UNKNOWN_00A = 10, NODE_UNKNOWN_2F6 = 758 };

#define IC_BYTES ((uint8_t *)&g_ic)

static inline const uint8_t *element(const uint8_t *parsed, unsigned offset)
{
    const uint8_t *ie;
    memcpy(&ie, parsed + offset, sizeof ie);
    return ie;
}

static inline uint32_t load32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof v);
    return v;
}

static inline void store32(uint8_t *p, uint32_t v)
{
    memcpy(p, &v, sizeof v);
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *v;
    memcpy(&v, p, sizeof v);
    return v;
}

/* Bit of passive_scan_send_probereq for a channel: 1..14 map to bits 1..14, 5 GHz channels to
   bits 1..28 (only bits below 16 survive the halfword), anything else to bit 0. */
static uint32_t passive_channel_bit(uint8_t channel)
{
    if ((uint8_t)(channel - 1) <= 13)
        return 1u << channel;
    int offset = channel - 36;
    if ((uint8_t)offset <= 28 && (offset & 3) == 0)
        return 1u << (offset / 4 + 1);
    offset = channel - 100;
    if ((uint8_t)offset <= 44 && (offset & 3) == 0)
        return 1u << (offset / 4 + 9);
    offset = channel - 149;
    if ((uint8_t)(channel + 107) <= 28 && (offset & 3) == 0)
        return 1u << (offset / 4 + 21);
    return 1;
}

static inline int mac_equal(const uint8_t *a, const uint8_t *b)
{
    return memcmp(a, b, 6) == 0;
}

/* Element of the beacon and the copy saved in the AP node: both absent, or equal. */
static int same_element(const uint8_t *ie, const uint8_t *saved, uint8_t saved_len)
{
    if (ie == NULL)
        return saved_len == 0;
    return saved_len != 0 && memcmp(ie, saved, saved_len) == 0;
}

static int same_element_id(const uint8_t *ie, const uint8_t *saved)
{
    if (ie == NULL)
        return saved == NULL;
    return saved != NULL && ie[2] == saved[2];
}

/*
 * Open BSS of an OWE transition pair: the beacon has no RSN element, carries
 * the configured SSID and an OWE transition element. Returns non-zero (the
 * regulatory in-range result) when the pair is accepted.
 */
static int open_transition_bss(const uint8_t *owe_ie, const uint8_t *bssid, int in_range)
{
    uint8_t *owe = sta_get_owe_data();
    uint8_t *vif = g_ic.sta_vif;
    uint32_t vif_state = load32(vif + VIF(state));
    uint8_t len = owe_ie[1];
    if (len <= 10)
        return 0;
    uint8_t owe_ssid_len = owe_ie[OWE_IE_SSID_LEN];
    if (owe_ssid_len + 10 >= len)
        return 0;
    if (vif[VIF(connect_status)] != NET80211_CONNECT_STATUS_CONNECTED) {
        const uint8_t *owe_bssid = owe_ie + OWE_IE_BSSID;
        if (!scan_owe_trans_bssid_valid(owe_bssid, bssid))
            return 0;
        const uint8_t *owe_ssid = owe_ie + OWE_IE_SSID;
        const uint8_t *nvs = scan_parse_beacon_nvs;
        if (owe_ssid_len == load32(nvs + NVS(sta_ssid)) &&
            memcmp(nvs + NVS(sta_ssid) + sizeof(uint32_t),
                   owe_ssid, owe_ssid_len) == 0) {
            wifi_log(1, 8, 1, "Error : SSID of open and owe bss are same");
            return 0;
        }
        if (IC_BYTES[IC(owe_transition_state)] & 2) {
            if (!mac_equal(owe + OWE_BSSID, bssid) || !mac_equal(owe + OWE_OPEN_BSSID, owe_bssid)) {
                wifi_log(1, 8, 4, "OWE and open transition ap bssid mismatch, not treated as OWE transition beacon");
                return 0;
            }
            IC_BYTES[IC(scan_flags)] |=
                NET80211_IC_SCAN_F_OWE_CHANNEL_VISITED;
        }
        if (vif_state != NET80211_S_INIT) {
            if (!mac_equal(owe + OWE_BSSID, bssid) || !mac_equal(owe + OWE_OPEN_BSSID, owe_bssid))
                return 0;
        } else {
            owe[OWE_CHANNEL] = chm_get_current_channel()[0];
            uint32_t n = owe_ssid_len > 32 ? 32 : owe_ssid_len;
            store32(owe + OWE_SSID_LEN, n);
            memset(owe + OWE_SSID, 0, 32);
            memcpy(owe + OWE_SSID, owe_ssid, n);
            memcpy(owe + OWE_OPEN_BSSID, owe_bssid, 6);
            memcpy(owe + OWE_BSSID, bssid, 6);
            uint8_t *rc = cnx_rc_search(owe_bssid);
            if (rc != NULL) {
                uint32_t saved = load32(owe + OWE_SSID_LEN);
                rc[NODE(owe_transition_ssid_len)] = (uint8_t)saved;
                memset(rc + NODE(owe_transition_ssid), 0, 32);
                memcpy(rc + NODE(owe_transition_ssid), owe + OWE_SSID,
                       (uint8_t)saved);
            }
        }
    }
    if (IC_BYTES[IC(owe_transition_state)] == 0)
        IC_BYTES[IC(owe_transition_state)] = 1;
    return in_range;
}

/*
 * Hidden OWE BSS of a transition pair (RSN present): its transition element
 * names the configured open SSID. Returns non-zero when accepted and copies
 * the open BSSID to open_bssid.
 */
static int owe_transition_bss(const uint8_t *parsed, const uint8_t *bssid, uint8_t *open_bssid)
{
    const uint8_t *owe_ie = element(parsed, PARSED_OWE);
    uint8_t *owe = sta_get_owe_data();
    uint8_t *vif = g_ic.sta_vif;
    uint32_t vif_state = load32(vif + VIF(state));
    uint8_t len = owe_ie[1];
    if (len <= 10)
        return 0;
    uint8_t ssid_len = owe_ie[OWE_IE_SSID_LEN];
    if (ssid_len + 10 >= len)
        return 0;
    if (vif[VIF(connect_status)] != NET80211_CONNECT_STATUS_CONNECTED) {
        const uint8_t *nvs = scan_parse_beacon_nvs;
        if (ssid_len != load32(nvs + NVS(sta_ssid)) ||
            memcmp(nvs + NVS(sta_ssid) + sizeof(uint32_t),
                   owe_ie + OWE_IE_SSID, ssid_len) != 0) {
            wifi_log(1, 8, 4, "SSID mismatch");
            return 0;
        }
        const uint8_t *open = owe_ie + OWE_IE_BSSID;
        if (!scan_owe_trans_bssid_valid(open, bssid))
            return 0;
        if (IC_BYTES[IC(owe_transition_state)] & 1) {
            if (!mac_equal(owe + OWE_OPEN_BSSID, bssid) || !mac_equal(owe + OWE_BSSID, open)) {
                wifi_log(1, 8, 4, "OWE and open transition ap bssid mismatch, not treated as OWE transition beacon");
                return 0;
            }
            IC_BYTES[IC(scan_flags)] |=
                NET80211_IC_SCAN_F_OWE_CHANNEL_VISITED;
        }
        if (vif_state != NET80211_S_INIT) {
            if (!mac_equal(owe + OWE_OPEN_BSSID, bssid) || !mac_equal(owe + OWE_BSSID, open))
                return 0;
        } else {
            memcpy(owe + OWE_BSSID, open, 6);
            memcpy(owe + OWE_OPEN_SSID,
                   scan_parse_beacon_nvs + NVS(sta_ssid), 36);
            owe[OWE_OPEN_CHANNEL] = chm_get_current_channel()[0];
            memcpy(owe + OWE_OPEN_BSSID, bssid, 6);
        }
    }
    if (IC_BYTES[IC(owe_transition_state)] == 0)
        IC_BYTES[IC(owe_transition_state)] = 2;
    memcpy(open_bssid, element(parsed, PARSED_OWE) + OWE_IE_BSSID, 6);
    return 1;
}

/*
 * Queue the scan result when the running scan asks for this BSS (wildcard, or
 * the specific SSID/BSSID of probe slot 1). Returns non-zero when a specific
 * SSID/BSSID matched; the match is then recorded in the scan history.
 */
static int queue_scan_result(const uint8_t *frame, const uint8_t *parsed, uint8_t channel, int rssi,
                             int rx_info, uint32_t rx_flag, uint32_t ftm)
{
    const uint8_t *ta = frame + offsetof(struct net80211_frame, addr2);
    struct net80211_scan *scan = g_scan;
    if (!(scan->ss_state & NET80211_SCAN_SS_RUNNING) || scan->probe_ssid_mode[0] != NET80211_SCAN_PROBE_NONE ||
        check_bss_queue(ta))
        return 0;
    scan = g_scan;
    const char *matched;
    if (scan->probe_ssid_mode[1] == NET80211_SCAN_PROBE_SPECIFIC) {
        const uint8_t *ssid = element(parsed, PARSED_SSID);
        uint32_t len = scan->probe_ssid[1].len;
        if (len != ssid[1] || strncmp((const char *)scan->probe_ssid[1].ssid, (const char *)ssid + 2, len) != 0)
            return 0;
        if (scan->bssid_set == 1) {
            if (!mac_equal(scan->bssid, ta))
                return 0;
            matched = "find matched ssid/bssid state";
        } else {
            matched = "find matched ssid state";
        }
    } else if (scan->bssid_set == 1) {
        if (!mac_equal(scan->bssid, ta))
            return 0;
        matched = "find matched bssid";
    } else {
        scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm);
        return 0;
    }
    scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm);
    wifi_log(1, 8, 5, matched);
    if (g_scan->type & 0x400) {
        g_scan->ss_state |= NET80211_SCAN_SS_MATCHED;
        wifi_log(1, 8, 5, "set terminate flag");
    }
    scan_update_scan_history((const char *)g_scan->probe_ssid[1].ssid, channel, element(parsed, PARSED_SSID)[1], ftm);
    return 1;
}

/* A connected station keeps a beacon only if its security elements match those of its AP. */
static int same_security_as_ap(const uint8_t *parsed, const uint8_t *ap)
{
    if (!same_element(element(parsed, PARSED_RSN),
                      ap + NODE(rsn_ie), ap[NODE(rsn_ie_len)]) ||
        !same_element(element(parsed, PARSED_WPA),
                      ap + NODE(wpa_ie), ap[NODE(wpa_ie_len)]))
        return 0;
    if (!same_element_id(element(parsed, PARSED_RSNXE),
                         load_ptr(ap + NODE(rsnxe_ie)))) {
        wifi_log(1, 8, 4, "RSNXE did not match correctly");
        return 0;
    }
    if (!same_element_id(element(parsed, PARSED_RSN_OVERRIDE),
                         load_ptr(ap + NODE(rsn_override_ie)))) {
        wifi_log(1, 8, 4, "RSNE Override IE did not match correctly");
        return 0;
    }
    if (!same_element_id(element(parsed, PARSED_RSN_OVERRIDE_2),
                         load_ptr(ap + NODE(rsn_override_2_ie)))) {
        wifi_log(1, 8, 4, "RSNE Override IE did not match correctly");
        return 0;
    }
    return 1;
}

int scan_parse_beacon(const uint8_t *rx, const uint8_t *parsed, uint32_t flag)
{
    const uint8_t *chan_rec = load_ptr(rx + EBUF(rx_metadata));
    const uint8_t *rx_ctrl = load_ptr(rx + EBUF(rx_control));
    uint8_t channel = chan_rec[RX_METADATA(channel)];
    uint8_t *vif = g_ic.sta_vif;
    int rssi = (int8_t)rx_ctrl[RX_CONTROL(rssi)];
    uint32_t rx_flag = load32(rx_ctrl + RX_CONTROL(flags)) >> 31;
    uint8_t *owe_data = sta_get_owe_data();
    uint8_t owe_enabled =
        scan_parse_beacon_nvs[NVS(sta_owe)];
    uint8_t open_bssid[6] = {0};
    int connected_ap = 0;
    const uint8_t *frame = load_ptr(load_ptr(rx + EBUF(desc)) +
                                    offsetof(struct net80211_lldesc, buf));
    const uint8_t *bssid = frame + offsetof(struct net80211_frame, addr3);

    if (vif != NULL) {
        const uint8_t *ap = load_ptr(vif + VIF(bss));
        if (ap != NULL &&
            vif[VIF(connect_status)] == NET80211_CONNECT_STATUS_CONNECTED)
            connected_ap = mac_equal(ap + NODE(macaddr), bssid);
    }
    int hidden = scan_check_hidden(element(parsed, PARSED_SSID));
    if (chm_get_chan_info(channel) == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_scan.c", 3608);
        for (;;) {
        }
    }
    int in_range = ieee80211_regdomain_chan_in_range(parsed[PARSED_CHANNEL]);
    if (!in_range) {
        wifi_log(1, 8, 4, "illegal scan channel = %d, drop it", parsed[PARSED_CHANNEL]);
        return -1;
    }
    if (parsed[PARSED_CHANNEL] != channel)
        return -1;
    if (sta_support_auto_mode_connect_passive_channel_hidden_ap() &&
        !(passive_channel_bit(channel) & PASSIVE_PROBE_BITS) && !ieee80211_regdomain_is_active_scan(channel)) {
        wifi_log(1, 8, 4, "receive beacon in passive scan channel = %d, send probe request", channel);
        PASSIVE_PROBE_BITS |= (uint16_t)passive_channel_bit(channel);
        (void)scan_send_probe();
    }

    /* transition: non-zero when this beacon is one half of the configured OWE transition pair. */
    int transition = 0;
    const uint8_t *owe_ie = element(parsed, PARSED_OWE);
    if (scan_parse_beacon_nvs[NVS(sta_owe)] && owe_ie != NULL) {
        const uint8_t *ssid = element(parsed, PARSED_SSID);
        uint8_t ssid_len = ssid[1];
        int ssid_hidden = scan_check_hidden(ssid);
        const uint8_t *nvs = scan_parse_beacon_nvs;
        if (ssid_len != 0 && element(parsed, PARSED_RSN) == NULL &&
            load32(nvs + NVS(sta_ssid)) == ssid_len &&
            memcmp(nvs + NVS(sta_ssid) + sizeof(uint32_t),
                   ssid + 2, ssid_len) == 0) {
            transition = open_transition_bss(owe_ie, bssid, in_range);
            if (!transition)
                goto transition_done;
        }
        if (g_scan->show_hidden == 0 && ssid_hidden && element(parsed, PARSED_RSN) != NULL)
            transition = owe_transition_bss(parsed, bssid, open_bssid) ? ssid_hidden : 0;
    }
transition_done:;

    /* keep: hidden SSIDs are kept only when they may be ours (or show_hidden is set). */
    int keep;
    if (!hidden) {
        keep = 0;
    } else if (connected_ap) {
        keep = connected_ap;
    } else if (transition && vif != NULL &&
               (vif[VIF(connect_status)] & 0xfb) ==
                   NET80211_CONNECT_STATUS_CONNECTING) {
        keep = transition;
    } else {
        if (g_scan->show_hidden == 0)
            return -1;
        keep = hidden;
    }
    if (g_scan->ss_state & NET80211_SCAN_SS_RUNNING)
        g_osi_funcs_p->_timer_disarm(g_chm + 36);
    if (flag == 0 &&
        (g_ic.ht2040_flags & NET80211_IC_HT2040_COEX_ENABLED))
        scan_parse_ht2040_coex(parsed);
    uint32_t ftm = 0;
    const uint8_t *ext = element(parsed, PARSED_EXT_CAP);
    if (ext != NULL && ext[1] > 8)
        ftm = (ext[10] >> 6) & 1;   /* Extended Capabilities bit 70: FTM responder */
    const uint8_t *ta = frame + offsetof(struct net80211_frame, addr2);
    int rx_info = (int16_t)(rx[EBUF(rx_info)] |
                            rx[EBUF(rx_info) + 1] << 8);

    int notify = 0;   /* forward to the supplicant's management handler */
    if (transition) {
        if (!hidden && wifi_sta_get_prof_password()[0] == 0 && g_scan->priority != 3) {
            uint8_t opclass = 0, owe_channel = 0;
            if ((g_scan->ss_state & NET80211_SCAN_SS_RUNNING) && !check_bss_queue(ta))
                scan_add_ssid(frame, parsed, rssi, rx_info, rx_flag, ftm);
            scan_parse_owe_opclass_chan(element(parsed, PARSED_OWE), &opclass, &owe_channel);
            if (opclass == 81 || opclass == 0)
                return 0;
            IC_BYTES[IC(owe_transition_state)] = 0;
            notify = transition;
        }
    } else if (owe_enabled && element(parsed, PARSED_OWE) != NULL && g_scan->priority != 3) {
        return 0;
    }
    if (queue_scan_result(frame, parsed, channel, rssi, rx_info, rx_flag, ftm))
        notify = in_range;

    const uint32_t *wps = g_ic.wps_cb;
    if (wps != NULL) {
        wps_scan_cb_t wps_cb = (wps_scan_cb_t)(uintptr_t)wps[0];
        if (wps_cb != NULL && load32(g_misc_nvs + 4) != 0) {
            uint8_t wps_info[24];
            scan_fill_wps_scan_ie(parsed, wps_info);
            wps_cb(wps_info);
        }
    }
    const struct wpa_funcs *wpa = g_ic.wpa_cb;
    int (*rx_mgmt)(uint8_t, uint8_t *, size_t, uint8_t *, int8_t, uint8_t, uint64_t) = wpa->wpa_sta_rx_mgmt;
    if (rx_mgmt != NULL && notify) {
        uint8_t type = flag ? IEEE80211_FC0_SUBTYPE_PROBE_RESP >> 4
                            : IEEE80211_FC0_SUBTYPE_BEACON >> 4;
        if ((g_ic.mgmt_frame_type_mask & (1u << type)) || (g_scan->ss_state & NET80211_SCAN_SS_RUNNING)) {
            uint8_t *rx_frame = load_ptr(load_ptr(rx + EBUF(desc)) +
                                         offsetof(struct net80211_lldesc, buf));
            uint16_t len;
            memcpy(&len, rx + EBUF(len), sizeof len);
            int8_t rx_rssi = (int8_t)load_ptr(rx + EBUF(rx_control))[RX_CONTROL(rssi)];
            uint8_t rx_channel = load_ptr(rx + EBUF(rx_metadata))[RX_METADATA(channel)];
            rx_mgmt(type, rx_frame + sizeof(struct net80211_frame), len,
                    rx_frame + offsetof(struct net80211_frame, addr2),
                    rx_rssi, rx_channel, hal_get_tsf_time(0));
        }
    }

    const uint8_t *nvs = scan_parse_beacon_nvs;
    uint32_t nvs_ssid_len = load32(nvs + NVS(sta_ssid));
    if (nvs_ssid_len + 1 <= 1) {
        wifi_log(1, 8, 5, "ssid not configure");
        return 0;
    }
    if (g_scan->priority == 3)
        return 0;
    if (!transition) {
        const uint8_t *ssid = element(parsed, PARSED_SSID);
        int ours = !keep && nvs_ssid_len == ssid[1] && memcmp(nvs + NVS(sta_ssid) + sizeof(uint32_t), ssid + 2, nvs_ssid_len) == 0;
        if (!ours && nvs[NVS(bssid_set)] && mac_equal(nvs + NVS(sta_bssid), bssid))
            ours = 1;
        if (!ours && keep && vif != NULL) {
            const uint8_t *ap = load_ptr(vif + VIF(bss));
            if (ap != NULL && mac_equal(ap + NODE(macaddr), bssid))
                ours = 1;
        }
        if (!ours && !connected_ap)
            return 0;
    }

    if ((g_ic.sta_vif[VIF(connect_status)] & 0xfb) !=
        NET80211_CONNECT_STATUS_CONNECTING)
        return 0;
    if (wifi_sta_get_prof_password()[0] != 0 || g_ic.wpa2_cb != NULL || g_ic.sta_dpp_configured) {
        uint16_t capinfo;
        memcpy(&capinfo, parsed + PARSED_CAPINFO, sizeof capinfo);
        if (!(capinfo & IEEE80211_CAPINFO_PRIVACY) && !g_ic.mesh_enabled) {
            wifi_log(1, 4, 4, "Open AP, but we want an encrypted AP, ignore");
            g_authmode_incompatible = 1;
            return -1;
        }
    }
    if (g_ic.sta_vif[VIF(connect_status)] == NET80211_CONNECT_STATUS_CONNECTED) {
        const uint8_t *ap = load_ptr(g_ic.sta_vif + VIF(bss));
        if (ap == NULL || ((uint8_t)(g_ic.sta_security.authmode - 11) > 1 && !same_security_as_ap(parsed, ap))) {
            wifi_log(1, 4, 4, "Not our AP, security level doesn't match");
            return -1;
        }
    }

    uint8_t *node = cnx_rc_search(bssid);
    int profile_ok = scan_profile_check(frame, parsed, flag, transition);
    if (!profile_ok && !g_in_blacklist_scanned_again && !connected_ap) {
        if (node != NULL && !g_ic.mesh_enabled)
            store32(node + NODE(flags), load32(node + NODE(flags)) & ~4u);
        return 0;
    }
    if (node != NULL) {
        node[NODE(chan)] = channel;
        cnx_rc_update_rssi(node, rssi, 2);
        int32_t threshold = (int32_t)g_ic.rssi_threshold;
        if (g_ic.sta_vif[VIF(connect_status)] == NET80211_CONNECT_STATUS_CONNECTED && threshold != 0 && (int8_t)node[NODE(rssi)] < threshold) {
            int32_t event_rssi = (int8_t)node[NODE(rssi)];
            g_ic.rssi_threshold = 0;
            wifi_event_post(NET80211_WIFI_EVENT_STA_BSS_RSSI_LOW,
                            &event_rssi, 4);
        }
        cnx_rc_update_state_metric(node, 6, 1);
        cnx_rc_update_age(node, 5, 0);
        const uint8_t *tim = element(parsed, PARSED_TIM);
        if (tim != NULL) {
            node[NODE(dtim_count)] = tim[2];
            node[NODE(dtim_period)] = tim[3];
        }
        store32(node + NODE(local_tsf),
                load32(load_ptr(rx + EBUF(rx_metadata)) +
                       RX_METADATA(timestamp)));
        cnx_update_bss_more(node, parsed, flag);
    } else {
        node = cnx_bss_alloc(bssid, rssi, parsed[PARSED_PHY]);
        if (node == NULL) {
            g_in_blacklist_scanned_again = 0;
            return -1;
        }
        cnx_bss_init(node, g_ic.sta_vif);
        node[NODE_UNKNOWN_2F6] = 0;
        node[NODE(owe_transition_ssid_len)] = 0;
        node[NODE(ftm_responder)] = (uint8_t)ftm;
        cnx_rc_update_rssi(node, rssi, 2);
        cnx_rc_update_state_metric(node, 10, 0);
        cnx_rc_update_age(node, 5, 0);
        cnx_update_bss(node, parsed, frame);
        ieee80211_amsdu_negotiate(node, parsed[PARSED_AMSDU], parsed[PARSED_SPP]);
        node[NODE(chan)] = channel;
        node[NODE(chan) + 1] = 0;
        node[NODE(authmode)] = parsed[PARSED_PHY];
        store32(node + NODE(local_tsf),
                load32(load_ptr(rx + EBUF(rx_metadata)) +
                       RX_METADATA(timestamp)));
        if (g_in_blacklist_scanned_again) {
            node[NODE(rc_skip)] = 1;
            store32(node + NODE(flags), load32(node + NODE(flags)) & ~4u);
        }
        cnx_update_bss_more(node, parsed, flag);
        node[NODE(phy_lr)] = parsed[PARSED_112] != 0;
        if (g_ic.mesh_enabled && !g_mesh_is_root && element(parsed, PARSED_MESH) == NULL)
            wifi_mesh_event_post(62, NULL, 0);
        else
            cnx_add_rc(node);
        scan_add_ssid_do((struct net80211_scan_bss *)g_ic.reserved_0d0, frame, parsed, rssi, rx_info, rx_flag);
        if (scan_parse_beacon_nvs[NVS(sta_scan_method)] == 0 && g_scan->priority == 2) {
            g_osi_funcs_p->_timer_disarm(g_chm + 56);
            g_osi_funcs_p->_timer_arm(g_chm + 56, 0, 0);
        }
    }

    if (vif[VIF(connect_status)] != NET80211_CONNECT_STATUS_CONNECTED &&
        load32(vif + VIF(state)) == NET80211_S_INIT) {
        if (transition && hidden) {
            memcpy(node + NODE(owe_transition_bssid), open_bssid, 6);
            if ((IC_BYTES[IC(owe_transition_state)] & 1) && mac_equal(owe_data + OWE_BSSID, open_bssid)) {
                uint32_t n = load32(owe_data + OWE_SSID_LEN);
                if (n > 32)
                    n = 32;
                node[NODE(owe_transition_ssid_len)] = (uint8_t)n;
                memset(node + NODE(owe_transition_ssid), 0, 32);
                memcpy(node + NODE(owe_transition_ssid), owe_data + OWE_SSID, n);
            }
        } else {
            memset(node + NODE(owe_transition_bssid), 0, 6);
            node[NODE(owe_transition_ssid_len)] = 0;
        }
    }
    if (g_in_blacklist_scanned_again) {
        g_in_blacklist_scanned_again = 0;
        return 0;
    }
    nvs = scan_parse_beacon_nvs;
    if (nvs[NVS(bssid_set)] &&
        (mac_equal(nvs + NVS(sta_bssid), bssid) || (transition && mac_equal(nvs + NVS(sta_bssid), node + NODE(macaddr))))) {
        g_scan->ss_state |= NET80211_SCAN_SS_MATCHED;
        if (owe_enabled && element(parsed, PARSED_OWE) == NULL)
            owe_trans_data_del();
        wifi_log(1, 8, 4, "bssid equal: ss_state=0x%x", g_scan->ss_state);
    }
    if (g_scan->type & 0x400) {
        g_scan->ss_state |= NET80211_SCAN_SS_MATCHED;
        if (owe_enabled && element(parsed, PARSED_OWE) == NULL)
            owe_trans_data_del();
        wifi_log(1, 8, 4, "profile match: ss_state=0x%x", g_scan->ss_state);
    }
    node[NODE_UNKNOWN_00A] |= 4;
    nvs = scan_parse_beacon_nvs;
    scan_update_scan_history((const char *)nvs + NVS(sta_ssid) + sizeof(uint32_t), channel, nvs[NVS(sta_ssid)], (uint8_t)ftm);
    return 0;
}
