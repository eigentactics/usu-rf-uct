/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* g_ic and g_wifi_nvs as byte views: retail .bss.g_ic is 4-aligned. */
extern uint8_t beacon_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern uint8_t *beacon_nvs __asm__("g_wifi_nvs");

#define IC(f)   offsetof(struct ieee80211com, f)
#define VAP(f)  offsetof(struct net80211_vap, f)
#define NVS(f)  offsetof(struct wifi_nvs, f)
#define EB(f)   offsetof(struct net80211_ebuf, f)
#define BO(f)   offsetof(struct net80211_beacon_offsets, f)
#define BCN(f)  offsetof(struct net80211_beacon_body, f)

/* These relocations address the table and the full state word directly. */
extern void *beacon_mesh_slots[] __asm__("esp_mesh_quick_funcs");
extern uint32_t beacon_mesh_ps_type __asm__("g_mesh_init_ps_type");

/* Keep the original calls to the library symbols. */
extern void *beacon_memset(void *, int, size_t) __asm__("memset");
extern void *beacon_memcpy(void *, const void *, size_t) __asm__("memcpy");

extern uint16_t ieee80211_getcapinfo(void *);
extern uint8_t *chm_get_home_channel(void);
extern uint8_t *chm_get_chan_info(uint8_t);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern uint8_t *ieee80211_add_rates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_xrates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_dsparams(uint8_t *, void *);
extern uint8_t *ieee80211_add_csa(uint8_t *);
extern uint8_t *ieee80211_add_countryie(uint8_t *, void *);
extern uint8_t *ieee80211_add_htcap(uint8_t *, void *);
extern uint8_t *ieee80211_add_htinfo(uint8_t *, void *);
extern uint8_t *ieee80211_add_extcap(uint8_t *, void *);
extern uint8_t *ieee80211_add_wme_param(uint8_t *, void *);
extern uint8_t *ieee80211_add_beacon_app_ies(uint8_t *, void *);
extern uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *, const void *, uint32_t, uint8_t);
extern uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *, uint32_t);
extern uint8_t *ieee80211_vnd_ie_set(uint8_t *, uint32_t);

static inline __attribute__((always_inline)) uint16_t load16(const uint8_t *p)
{
    uint16_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint32_t load32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static inline __attribute__((always_inline)) void store16(uint8_t *p, uint16_t v)
{
    uint16_t stored = v;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

static inline __attribute__((always_inline)) void store_ptr(uint8_t *p, const uint8_t *value)
{
    const uint8_t *stored = value;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

typedef const uint8_t *(*beacon_ie_source)(uint32_t *);
typedef uint8_t *(*mesh_mac_ie)(uint8_t *, uint8_t *);
typedef uint8_t *(*mesh_ssid_ie)(uint8_t *, uint8_t *, const uint8_t *, uint8_t);
typedef uint8_t *(*mesh_ps_ie)(uint32_t, uint8_t *, uint8_t *);

void ieee80211_beacon_construct(uint8_t *packet, uint8_t *body,
                               uint8_t *offsets, uint8_t *node)
{
    uint8_t *vap = load_ptr(node);
    uint8_t *nvs = beacon_nvs;

    beacon_memset(offsets, 0, sizeof(struct net80211_beacon_offsets));
    beacon_memset(body, 0, sizeof(((struct net80211_beacon_body *)0)->timestamp));
    store16(body + BCN(beacon_interval), load16(beacon_nvs + NVS(bcn_interval)));

    uint16_t caps = ieee80211_getcapinfo(node);
    store_ptr(offsets + BO(caps), body + BCN(capinfo));
    /* SSID element after the fixed body */
    uint8_t *ssid_ie = body + sizeof(struct net80211_beacon_body);
    ssid_ie[0] = IEEE80211_ELEMID_SSID;
    uint32_t flags = load32(beacon_ic + IC(flags));
    store16(body + BCN(capinfo), caps);

    uint8_t *p = ssid_ie + 2;
    if ((flags & NET80211_IC_F_HIDE_SSID) || beacon_nvs[NVS(ap_hidden)] == 1) {
        ssid_ie[1] = 0;
    } else {
        /* nvs ap.ssid: a 32-bit length, then the SSID bytes */
        ssid_ie[1] = (uint8_t)load32(nvs + NVS(ap_ssid));
        p = beacon_memcpy(p, nvs + NVS(ap_ssid) + 4, load32(nvs + NVS(ap_ssid)));
        p += load32(nvs + NVS(ap_ssid));
    }

    /* rate_count followed by rates[]: the rate set the IE builders take */
    const uint8_t *rates = vap + VAP(rate_count);
    p = ieee80211_add_rates(p, rates);
    uint8_t *home = chm_get_home_channel();
    uint8_t *channel = chm_get_chan_info(home[0]);
    p = ieee80211_add_dsparams(p, channel);

    uint32_t mode = load32(vap + VAP(iface));
    store_ptr(offsets + BO(tim), p);
    if (mode == NET80211_IFACE_AP) {
        /* TIM: DTIM count, DTIM period, bitmap control, one bitmap byte */
        p[0] = IEEE80211_ELEMID_TIM;
        p[1] = 6;
        p[2] = 0;
        uint32_t mesh = load32(beacon_ic + IC(mesh_enabled));
        uint8_t period = beacon_nvs[NVS(ap_dtim_period)];
        p[3] = mesh ? 1 : period;
        p[4] = 0;
        p[5] = 0;
        p[6] = 0;
        p[7] = 0;
        p += 8;
        store16(offsets + BO(tim_len), 1);
    }

    store_ptr(offsets + BO(tim_trailer), p);
    if (beacon_ic[IC(csa_in_progress)] == 1 && beacon_ic[IC(csa_count)] != 0)
        p = ieee80211_add_csa(p);
    p = ieee80211_add_countryie(p, beacon_ic);

    uint8_t phy = vap[VAP(phymode)];
    if (phy == NET80211_PHY_11BG || phy == NET80211_PHY_11BGN) {
        store_ptr(offsets + BO(erp), p);
        p[0] = IEEE80211_ELEMID_ERP;
        p[1] = 1;
        uint32_t erp_flags = load32(beacon_ic + IC(flags));
        /* NET80211_IC_F_USEPROT (bit 20) -> Use_Protection (bit 1) */
        p[2] = (uint8_t)(((erp_flags >> 19) & IEEE80211_ERP_USE_PROTECTION) |
                         ((erp_flags & NET80211_IC_F_USEBARKER) ? IEEE80211_ERP_LONG_PREAMBLE : 0u));
        p += 3;
    }

    p = ieee80211_add_xrates(p, rates);
    if (load32(vap + VAP(hostap_priv)) != 0) {
        uint8_t *ops = load_ptr(beacon_ic + IC(wpa_cb));
        uint32_t len = 0;
        beacon_ie_source source =
            (beacon_ie_source)(uintptr_t)load32(ops + offsetof(struct wpa_funcs, wpa_ap_get_wpa_ie));
        const uint8_t *ie = source(&len);
        if (ie != NULL) {
            beacon_memcpy(p, ie, len);
            p += len;
        }
    }

    if (phy == 3) {
        p = ieee80211_add_htcap(p, node);
        store_ptr(offsets + BO(htinfo), p);
        p = ieee80211_add_htinfo(p, node);
    }

    p = ieee80211_add_extcap(p, node);
    if (load32(vap + VAP(flags)) & NET80211_VAP_F_WME)
        p = ieee80211_add_wme_param(p, NULL);

    if (load32(beacon_ic + IC(mesh_enabled)) != 0) {
        _Alignas(uint32_t) uint8_t mac[6] = {0};
        wifi_get_macaddr(1, mac);
        p = ((mesh_mac_ie)beacon_mesh_slots[15])(p, mac);
        p = ((mesh_ssid_ie)beacon_mesh_slots[17])(p, mac, nvs + NVS(ap_ssid) + 4,
                                                  nvs[NVS(ap_ssid)]);
        p = ((mesh_mac_ie)beacon_mesh_slots[14])(p, mac);
        p = ((mesh_mac_ie)beacon_mesh_slots[16])(p, mac);
        if (beacon_mesh_ps_type != 0)
            p = ((mesh_ps_ie)beacon_mesh_slots[18])(128, p, mac);
    }

    p = ieee80211_add_beacon_app_ies(p, beacon_ic);
    uint8_t *manufacturer = load_ptr(beacon_ic + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_BEACON));
    if (manufacturer != NULL) {
        uint32_t len = load32(manufacturer + 4);
        if (len != 0)
            p = ieee80211_add_ie_vendor_esp_manufacturer(
                p, manufacturer + 1, len, manufacturer[8]);
    }
    p = ieee80211_vnd_lora_ie_set(p, NET80211_VND_IE_TYPE_BEACON);
    p = ieee80211_vnd_ie_set(p, NET80211_VND_IE_TYPE_BEACON);

    uint32_t trailer = load32(offsets + BO(tim_trailer));
    uint16_t head_len = load16(packet + EB(hdr_len));
    store16(offsets + BO(tim_trailer_len), (uint16_t)((uintptr_t)p - trailer));
    uint8_t *descriptor = load_ptr(packet + EB(desc));
    uint32_t base = load32(descriptor + offsetof(struct net80211_lldesc, buf));
    store16(packet + EB(len), (uint16_t)((uintptr_t)p - (base + head_len)));
}
