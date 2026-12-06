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
#include "net80211/chm.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

extern void *esp_mesh_quick_funcs[];

extern void wifi_log(int, int, int, const char *, ...);
extern uint8_t *chm_get_home_channel(void);
extern uint8_t *chm_get_chan_info(uint8_t);
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern uint16_t ieee80211_getcapinfo(void *);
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
extern uint8_t *add_appie(uint8_t *, const uint8_t *);
extern uint8_t *ieee80211_add_probe_resp_app_ies(uint8_t *, void *);
extern uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *, const void *, uint32_t, uint8_t);
extern uint16_t ieee80211_vnd_lora_ie_size(uint32_t);
extern uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");
extern uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *, uint32_t);
extern uint8_t *ieee80211_vnd_ie_set(uint8_t *, uint32_t);

/* Keep these as calls to the original external libc symbols. */
extern void *frame_memset(void *, int, size_t) __asm__("memset");
extern void *frame_memcpy(void *, const void *, size_t) __asm__("memcpy");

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

static inline __attribute__((always_inline)) void store16(uint8_t *p, uint16_t value)
{
    uint16_t stored = value;
    __builtin_memcpy(__builtin_assume_aligned(p, sizeof(stored)), &stored, sizeof(stored));
}

struct net80211_ebuf *ieee80211_alloc_proberesp(
    struct net80211_node *context, uint32_t flags)
{
    typedef const uint8_t *(*extra_ie_fn)(uint32_t *);
    typedef uint8_t *(*mesh_ie_fn)(uint8_t *, uint8_t *);

    uint8_t *nvs = (uint8_t *)g_wifi_nvs;
    uint8_t *p;
    uint32_t extra_len = 0;
    struct net80211_vap *vap;

    if (context == NULL ||
        (vap = (struct net80211_vap *)load_ptr(
             (const uint8_t *)context +
             offsetof(struct net80211_node, vap))) == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 4542);
        for (;;) {
        }
    }

    uint8_t *home = chm_get_home_channel();
    uint8_t *channel = chm_get_chan_info(home[0]);
    uint32_t ds_len =
        channel != NULL &&
        (load32(channel + offsetof(struct chm_chan_info, flags)) & 0x180u) ? 3u : 0u;

    const uint8_t *extra = load_ptr(
        (const uint8_t *)vap + offsetof(struct net80211_vap, hostap_priv));
    if (extra != NULL) {
        uint8_t *ops = load_ptr(
            (const uint8_t *)&g_ic + offsetof(struct ieee80211com, wpa_cb));
        extra_ie_fn get_extra = (extra_ie_fn)(uintptr_t)load32(
            ops + offsetof(struct wpa_funcs, wpa_ap_get_wpa_ie));
        extra = get_extra(&extra_len);
    }

    uint32_t lora_len = ieee80211_vnd_lora_ie_size(NET80211_VND_IE_TYPE_PROBE_RESP);
    uint32_t vendor_len = ieee80211_vnd_ie_size_part0(NET80211_VND_IE_TYPE_PROBE_RESP);
    uint8_t *rates = &vap->rate_count;
    uint32_t nrates = rates[0];

    uint32_t capacity =
        (uint16_t)(147u + extra_len +
                   load16(nvs + offsetof(struct wifi_nvs, ap_ssid)) + ds_len);
    capacity += lora_len + vendor_len;
    capacity += nrates <= 6u ? nrates + 2u : 10u;
    capacity += nrates > 7u ? nrates - 5u : 0u;
    capacity += g_ic.csa_in_progress == 1 ? sizeof(struct net80211_csa_ie) : 0u;

    const uint8_t *app = load_ptr((const uint8_t *)&g_ic + 100);
    if (app != NULL)
        capacity += load16(app);
    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0)
        capacity += 71u;

    const uint8_t *probe_app = load_ptr(
        (const uint8_t *)&g_ic + offsetof(struct ieee80211com, appie_ext) +
        sizeof(void *));   /* set_appie type 12, WIFI_APPIE_RAM_PROBE_RSP */
    if (probe_app != NULL)
        capacity += load16(probe_app);

    const uint8_t *manufacturer = load_ptr(
        (const uint8_t *)&g_ic + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_PROBE_RESP));
    if (manufacturer != NULL && load32(manufacturer + 4) != 0)
        capacity += 10u + manufacturer[8];

    uint16_t body_capacity = (uint16_t)capacity;
    struct net80211_ebuf *eb = ieee80211_getmgtframe(
        &p, sizeof(struct net80211_frame), body_capacity);
    if (eb == NULL)
        return NULL;

    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len),
            sizeof(struct net80211_frame));
    /* fixed body (struct net80211_beacon_body): timestamp, interval, capinfo */
    frame_memset(p, 0, sizeof(((struct net80211_beacon_body *)0)->timestamp));
    store16(p + offsetof(struct net80211_beacon_body, beacon_interval),
            load16((const uint8_t *)g_wifi_nvs + offsetof(struct wifi_nvs, bcn_interval)));
    p += offsetof(struct net80211_beacon_body, capinfo);

    uint16_t capinfo = ieee80211_getcapinfo(context);
    uint32_t ssid_len = load32(nvs + offsetof(struct wifi_nvs, ap_ssid));
    store16(p, capinfo);
    p[2] = IEEE80211_ELEMID_SSID;
    p[3] = (uint8_t)ssid_len;

    uint8_t *ssid = p + 4;
    if (ssid_len != 0)
        ssid = frame_memcpy(ssid,
                            nvs + offsetof(struct wifi_nvs, ap_ssid) + 4,
                            ssid_len);

    uint8_t *end = ieee80211_add_rates(ssid + ssid_len, rates);
    end = ieee80211_add_xrates(end, rates);
    p = ieee80211_add_dsparams(end, channel);
    if (g_ic.csa_in_progress == 1 && g_ic.csa_count != 0)
        p = ieee80211_add_csa(p);

    p = ieee80211_add_countryie(p, &g_ic);
    if (load32((const uint8_t *)vap +
               offsetof(struct net80211_vap, hostap_priv)) != 0 &&
        extra != NULL) {
        frame_memcpy(p, extra, extra_len);
        p += extra_len;
    }

    if (vap->phymode == NET80211_PHY_11BGN && flags != 1) {
        p = ieee80211_add_htcap(p, context);
        p = ieee80211_add_htinfo(p, context);
    }

    p = ieee80211_add_extcap(p, context);
    if (load32((const uint8_t *)vap +
               offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_WME)
        p = ieee80211_add_wme_param(p, NULL);

    app = load_ptr((const uint8_t *)&g_ic + 100);
    if (app != NULL)
        p = add_appie(p, app);

    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        _Alignas(4) uint8_t mac[6] = {0};
        wifi_get_macaddr(1, mac);
        mesh_ie_fn add_mesh = (mesh_ie_fn)esp_mesh_quick_funcs[15];
        p = add_mesh(p, mac);
    }

    p = ieee80211_add_probe_resp_app_ies(p, &g_ic);
    manufacturer = load_ptr(
        (const uint8_t *)&g_ic + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_PROBE_RESP));
    if (manufacturer != NULL) {
        uint32_t len = load32(manufacturer + 4);
        if (len != 0) {
            p = ieee80211_add_ie_vendor_esp_manufacturer(
                p, manufacturer + 1, len, manufacturer[8]);
        }
    }

    p = ieee80211_vnd_lora_ie_set(p, NET80211_VND_IE_TYPE_PROBE_RESP);
    end = ieee80211_vnd_ie_set(p, NET80211_VND_IE_TYPE_PROBE_RESP);
    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len),
            sizeof(struct net80211_frame));
    uint8_t *desc = load_ptr(
        (const uint8_t *)eb + offsetof(struct net80211_ebuf, desc));
    p = end;
    uint16_t body_len =
        (uint16_t)((uintptr_t)p -
                   ((uintptr_t)load32(
                        desc + offsetof(struct net80211_lldesc, buf)) +
                    sizeof(struct net80211_frame)));
    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len), body_len);

    if (body_len > body_capacity) {
        wifi_log(1, 2048, 1, "%s %d\n", "ieee80211_output.c", 4801);
        for (;;) {
        }
    }

    return eb;
}
