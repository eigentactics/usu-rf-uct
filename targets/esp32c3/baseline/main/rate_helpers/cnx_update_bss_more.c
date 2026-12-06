/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/input.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/vap.h"

/* Unsized views preserve the retail-like -Os instruction schedule. */
extern uint8_t *cnx_update_bss_nvs_bytes __asm__("g_wifi_nvs");
extern void **cnx_update_bss_osi_slots __asm__("g_osi_funcs_p");
extern void *esp_mesh_quick_funcs[];
extern uint8_t is_connected_sync;

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define NVS_ADDR(member) \
    (cnx_update_bss_nvs_bytes + offsetof(struct wifi_nvs, member))
#define OSI_SLOT(member) \
    cnx_update_bss_osi_slots[offsetof(struct wifi_osi_funcs, member) / \
                             sizeof(void *)]
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

/* The RV32 code reads this symbol with a word load. */
extern uint32_t mesh_init_ps_word __asm__("g_mesh_init_ps_type");

extern int ieee80211_sta_is_connected(void);
extern void cnx_sta_pm_part0(uint8_t *) __asm__("cnx_sta_pm.part.0");
extern void ieee80211_set_shortslottime(void *, int);
extern int ieee80211_parse_wmeparams(void *, void *);
extern void ieee80211_wme_updateparams(void *, void *);
extern void ieee80211_setup_rates(void *, void *, void *, uint32_t);
extern int ieee80211_is_ht_cipher(void);
extern void ieee80211_setup_phy_mode(void *, int);
extern void ieee80211_ht_updateparams(void *, void *, void *);
extern void ieee80211_update_channel(void *);
extern void ieee80211_regdomain_update_in_connect(void *, void *);
extern void ieee80211_set_max_rate(void *);
extern void ieee80211_parse_obss_scan_param(void *, void *);

/* Keep the explicit library calls, including fixed-size copies and clears. */
extern void *bss_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *bss_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t bss_u16 __attribute__((__may_alias__));
typedef uint32_t bss_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const uint8_t *p, size_t offset)
{
    return *(const bss_u16 *)(p + offset);
}

static inline uint32_t load32(const uint8_t *p, size_t offset)
{
    return *(const bss_u32 *)(p + offset);
}

static inline uint8_t *load_ptr(const uint8_t *p, size_t offset)
{
    return (uint8_t *)(uintptr_t)load32(p, offset);
}

static inline void store16(uint8_t *p, size_t offset, uint16_t value)
{
    *(bss_u16 *)(p + offset) = value;
}

static inline void store32(uint8_t *p, size_t offset, uint32_t value)
{
    *(bss_u32 *)(p + offset) = value;
}

static void update_heap_ie(uint8_t *bss, size_t dst_offset,
                           uint8_t *scan, size_t src_offset)
{
    uint8_t *src = load_ptr(scan, src_offset);
    uint8_t *dst = load_ptr(bss, dst_offset);

    if (!src) {
        if (dst)
            ((void (*)(void *))OSI_SLOT(_free))(dst);
        store32(bss, dst_offset, 0);
        return;
    }

    size_t len = src[1];
    if (!dst || dst[1] < len) {
        if (dst) {
            ((void (*)(void *))OSI_SLOT(_free))(dst);
            len = load_ptr(scan, src_offset)[1];
        }
        dst = ((void *(*)(size_t))OSI_SLOT(_wifi_malloc))(len + 2);
        store32(bss, dst_offset, (uint32_t)(uintptr_t)dst);
    }

    src = load_ptr(scan, src_offset);
    dst = load_ptr(bss, dst_offset);
    bss_memcpy(dst, src, (size_t)src[1] + 2);
}

void cnx_update_bss_more(uint8_t *bss, uint8_t *scan, int mode)
{
    uint8_t *active_bss = load_ptr(NET80211_CNX_BYTES,
                                   NET80211_CNX_OFFSET(current_bss));

    if (load32(scan, NET80211_PROFILE_OFFSET(wps_ie)))
        *NODE_ADDR(bss, wps) = 1;

    if (load32(NET80211_IC_BYTES, NET80211_IC_OFFSET(mesh_enabled))) {
        uint16_t interval = load16(scan,
                                   NET80211_PROFILE_OFFSET(beacon_interval));

        if (interval != load16(NVS_ADDR(bcn_interval), 0)) {
            uint8_t *sta = load_ptr(NET80211_IC_BYTES,
                                    NET80211_IC_OFFSET(sta_vif));

            if (sta && load32(sta, offsetof(struct net80211_vap, state)) ==
                           NET80211_S_RUN &&
                load32(sta, offsetof(struct net80211_vap, bss)) &&
                interval >= (mesh_init_ps_word ? 300 : 1000)) {
                ((void (*)(uint32_t))esp_mesh_quick_funcs[12 / 4])(
                    load16(NODE_ADDR(bss, intval), 0));
            }
        }
    }

    uint16_t interval = load16(scan, NET80211_PROFILE_OFFSET(beacon_interval));
    int interval_changed = load16(NODE_ADDR(bss, intval), 0) != interval;
    if (interval_changed)
        store16(NODE_ADDR(bss, intval), 0, interval);

    if (*VAP_ADDR(load_ptr(NET80211_IC_BYTES,
                           NET80211_IC_OFFSET(sta_vif)),
                  connect_status) != NET80211_CONNECT_STATUS_CONNECTED) {
        update_heap_ie(bss, offsetof(struct net80211_node, rsnxe_ie), scan,
                       NET80211_PROFILE_OFFSET(rsnxe_ie));

        uint8_t *ie = load_ptr(scan, NET80211_PROFILE_OFFSET(rsn_ie));
        if (ie && ie[1] <= 62) {
            *NODE_ADDR(bss, rsn_ie_len) = (uint8_t)(ie[1] + 2);
            bss_memcpy(NODE_ADDR(bss, rsn_ie), ie, (size_t)ie[1] + 2);
        } else if (NET80211_IC_BYTES[
                       NET80211_IC_OFFSET(sta_security.authmode)] !=
                       NET80211_AUTH_WPA3_OWE || ie) {
            bss_memset(NODE_ADDR(bss, rsn_ie), 0,
                       sizeof(((struct net80211_node *)0)->rsn_ie));
            *NODE_ADDR(bss, rsn_ie_len) = 0;
        }

        update_heap_ie(bss, offsetof(struct net80211_node, rsn_override_ie), scan,
                       NET80211_PROFILE_OFFSET(rsn_override_ie));
        update_heap_ie(bss, offsetof(struct net80211_node, rsn_override_2_ie), scan,
                       NET80211_PROFILE_OFFSET(rsn_override_2_ie));

        ie = load_ptr(scan, NET80211_PROFILE_OFFSET(wpa_ie));
        if (ie && ie[1] <= 62) {
            *NODE_ADDR(bss, wpa_ie_len) = (uint8_t)(ie[1] + 2);
            bss_memcpy(NODE_ADDR(bss, wpa_ie), ie, (size_t)ie[1] + 2);
        } else {
            bss_memset(NODE_ADDR(bss, wpa_ie), 0,
                       sizeof(((struct net80211_node *)0)->wpa_ie));
            *NODE_ADDR(bss, wpa_ie_len) = 0;
        }

        uint16_t config516 = load16(
            NET80211_IC_BYTES, NET80211_IC_OFFSET(sta_security.pmf_config));
        uint8_t config510 = NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.pairwise_cipher)];
        store16(NODE_ADDR(bss, sta_security.pmf_config), 0, config516);
        *NODE_ADDR(bss, pmf_enabled) = config516 != 0;
        uint8_t config656 = NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_h2e)];
        *NODE_ADDR(bss, sta_security.pairwise_cipher) = config510;
        *NODE_ADDR(bss, sae_h2e) = config656 != 0;
        *NODE_ADDR(bss, sae_pk) =
            NET80211_IC_BYTES[NET80211_IC_OFFSET(sae_pk)] != 0;
        store16(NODE_ADDR(bss, sta_security.auth_word), 0,
                load16(NET80211_IC_BYTES,
                       NET80211_IC_OFFSET(sta_security.auth_word)));
        *NODE_ADDR(bss, sta_security.group_cipher) = NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.group_cipher)];
        *NODE_ADDR(bss, sta_security.mgmt_group_cipher) = NET80211_IC_BYTES[
            NET80211_IC_OFFSET(sta_security.mgmt_group_cipher)];
    }

    if (mode == 0) {
        uint8_t *ie = load_ptr(scan, NET80211_PROFILE_OFFSET(tim_ie));
        if (ie) {
            *NODE_ADDR(bss, dtim_count) = ie[2];
            *NODE_ADDR(bss, dtim_period) = ie[3];
        }
    }

    uint16_t field8 = load16(scan, NET80211_PROFILE_OFFSET(erp_info));
    uint8_t *timestamp = load_ptr(scan, NET80211_PROFILE_OFFSET(timestamp));
    store16(NODE_ADDR(bss, erp_info), 0, field8);
    bss_memcpy(NODE_ADDR(bss, bss_tsf), timestamp,
               sizeof(((struct net80211_node *)0)->bss_tsf));

    if (load32(NET80211_IC_BYTES, NET80211_IC_OFFSET(mesh_enabled)) &&
        ieee80211_sta_is_connected()) {
        ((void (*)(uint32_t, uint32_t, int, uint32_t))
            esp_mesh_quick_funcs[116 / 4])(
                load16(NODE_ADDR(bss, intval), 0),
                is_connected_sync, interval_changed, 0);
        is_connected_sync = 1;

        if (mesh_init_ps_word &&
            ((int (*)(void))esp_mesh_quick_funcs[144 / 4])()) {
            cnx_sta_pm_part0(bss);
        }
    }

    uint16_t capability = load16(scan, NET80211_PROFILE_OFFSET(capinfo));
    if (((load16(NODE_ADDR(bss, capinfo), 0) ^ capability) &
         IEEE80211_CAPINFO_SHORTSLOT) && active_bss == bss)
        ieee80211_set_shortslottime(NET80211_IC_BYTES,
                                    capability & IEEE80211_CAPINFO_SHORTSLOT);
    store16(NODE_ADDR(bss, capinfo), 0,
            load16(scan, NET80211_PROFILE_OFFSET(capinfo)));

    uint8_t *wme;
    if ((load32(load_ptr(NODE_ADDR(bss, vap), 0),
                offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_WME) &&
        (wme = load_ptr(scan, NET80211_PROFILE_OFFSET(wme_ie))) != NULL) {
        store32(NODE_ADDR(bss, flags), 0,
                load32(NODE_ADDR(bss, flags), 0) | NET80211_NODE_F_QOS);
        if (ieee80211_parse_wmeparams(bss, wme) > 0 && active_bss == bss)
            ieee80211_wme_updateparams(bss,
                                       NODE_ADDR(bss, wme_param_count));
    } else if (*NODE_ADDR(bss, wme_param_count)) {
        bss_memset(NODE_ADDR(bss, wme_param_count), 0, 29);
    }

    uint32_t mac_time = *(volatile uint32_t *)(uintptr_t)0x60035000u;
    uint8_t *extended_rates =
        load_ptr(scan, NET80211_PROFILE_OFFSET(xrates_ie));
    uint8_t *rates = load_ptr(scan, NET80211_PROFILE_OFFSET(rates_ie));
    store32(NODE_ADDR(bss, rx_timestamp), 0, mac_time);
    ieee80211_setup_rates(bss, rates, extended_rates, 0);

    int ht = load_ptr(scan, NET80211_PROFILE_OFFSET(htcap_ie)) ?
        ieee80211_is_ht_cipher() : 0;
    ieee80211_setup_phy_mode(bss, ht & 1);

    uint8_t *ht_cap = load_ptr(scan, NET80211_PROFILE_OFFSET(htcap_ie));
    uint8_t *ht_info;
    if (ht_cap &&
        (ht_info = load_ptr(scan, NET80211_PROFILE_OFFSET(htinfo_ie))) != NULL &&
        (load32(load_ptr(NODE_ADDR(bss, vap), 0),
                offsetof(struct net80211_vap, flags_ht)) & IEEE80211_FHT_HT)) {
        ieee80211_ht_updateparams(bss, ht_cap, ht_info);
    } else if (NODE_ADDR(bss, chan)[1]) {
        uint8_t *owner = load_ptr(NODE_ADDR(bss, vap), 0);
        NODE_ADDR(bss, chan)[1] = 0;
        if (load_ptr(VAP_ADDR(owner, bss), 0) == bss) {
            VAP_ADDR(owner, chan)[1] = 0;
            ieee80211_update_channel(NODE_ADDR(bss, chan));
        }
    }

    ieee80211_regdomain_update_in_connect(
        bss, load_ptr(scan, NET80211_PROFILE_OFFSET(country_ie)));
    ieee80211_set_max_rate(bss);

    if (load32(NET80211_IC_BYTES, NET80211_IC_OFFSET(ht2040_flags)) &
        NET80211_IC_HT2040_COEX_ENABLED) {
        uint8_t *obss = load_ptr(scan, NET80211_PROFILE_OFFSET(obss_scan_ie));
        if (obss)
            ieee80211_parse_obss_scan_param(bss, obss);
    }
}

#undef VAP_ADDR
#undef OSI_SLOT
#undef NVS_ADDR
#undef NODE_ADDR
