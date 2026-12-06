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
#include "net80211/ht.h"
#include "net80211/output.h"
#include "net80211/vap.h"

#define IC_BYTES ((uint8_t *)&g_ic)
/* g_ic.sta_security.dot11_authmode / .authmode (enum net80211_authmode) */
#define IC_STA_DOT11_AUTHMODE \
    (offsetof(struct ieee80211com, sta_security) + offsetof(struct net80211_sta_security, dot11_authmode))
#define IC_STA_AUTHMODE \
    (offsetof(struct ieee80211com, sta_security) + offsetof(struct net80211_sta_security, authmode))

extern uint8_t *g_misc_nvs;
extern uint8_t g_mesh_init_ps_type;
extern void **esp_mesh_quick_funcs;
extern uint8_t len_dh_ie;

extern void wifi_log(int, int, int, const char *, ...);
extern void *sta_get_owe_data(void);
extern uint16_t ieee80211_getcapinfo(void *);
extern uint16_t ieee80211_vnd_lora_ie_size(uint32_t);
extern uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");
extern struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **, uint32_t,
                                                   uint32_t);
extern uint8_t *ieee80211_add_rates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_xrates(uint8_t *, const void *);
extern uint8_t *ieee80211_add_supportedchannels(uint8_t *, void *);
extern int ieee80211_is_ht_cipher(void);
extern uint8_t *ieee80211_add_htcap(uint8_t *, void *);
extern int sta_is_bss_max_idle_enabled(void);
extern uint32_t ic_get_keep_alive_time(void);
extern uint8_t *ieee80211_add_bss_max_idle(uint8_t *, void *);
extern int esp_wifi_sta_prof_is_wpa_internal(void);
extern uint8_t *ieee80211_add_dh_param(uint8_t *);
extern uint8_t *ieee80211_add_htcap_vendor(uint8_t *, void *);
extern uint8_t *add_appie(uint8_t *, const uint8_t *);
extern uint8_t *ieee80211_add_assoc_req_ies(uint8_t *, void *);
extern uint8_t *ieee80211_add_extcap(uint8_t *, void *);
extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern uint8_t *ieee80211_add_ie_vendor_esp_manufacturer(
    uint8_t *, const void *, uint32_t, uint8_t);
extern uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *, uint32_t);
extern uint8_t *ieee80211_vnd_ie_set(uint8_t *, uint32_t);

/* Use the external symbols even for fixed-size copies. */
extern void *assoc_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int assoc_memcmp(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint16_t load16(const void *p)
{
    return *(const alias_u16 *)p;
}

static inline uint32_t load32(const void *p)
{
    return *(const alias_u32 *)p;
}

static inline uint8_t *load_ptr(const void *p)
{
    return (uint8_t *)(uintptr_t)load32(p);
}

static inline void store16(void *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline uint16_t optional_size(const uint8_t *p)
{
    return p != NULL ? load16(p) : 0;
}

/* The original uses a word load at this symbol, despite its byte declaration. */
static inline uint32_t mesh_ps_word(void)
{
    uint32_t word;
#ifdef __riscv
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(word) : "r"(&g_mesh_init_ps_type) : "memory");
#else
    word = *(const volatile alias_u32 *)(const void *)&g_mesh_init_ps_type;
#endif
    return word;
}

/* The quick-function slots are relative to the symbol, not its contents. */
static inline uintptr_t mesh_slot(unsigned offset)
{
    uintptr_t entry;
    uintptr_t address = (uintptr_t)&esp_mesh_quick_funcs + offset;
#ifdef __riscv
    __asm__ volatile ("lw %0, 0(%1)"
                      : "=r"(entry) : "r"(address) : "memory");
#else
    entry = *(const volatile alias_u32 *)address;
#endif
    return entry;
}

static uint8_t *copy_stored_ie(uint8_t *p, const uint8_t *ie)
{
    uint8_t *dest = assoc_memcpy(p, ie + 2, (size_t)ie[3] + 2);
    return dest + ie[3] + 2;
}

struct net80211_ebuf *ieee80211_assoc_req_construct(
    struct net80211_node *node, int subtype)
{
    /* WME Information element: OUI 00:50:f2, type 2, subtype 0, version 1 */
    static const uint8_t wme_info[9] = {
        IEEE80211_ELEMID_VENDOR, 0x07, 0x00, 0x50, 0xf2, 0x02, 0x00, 0x01, 0x00
    };
    uint8_t *initial_nvs = (uint8_t *)g_wifi_nvs;
    struct net80211_vap *ctx;

    if (node == NULL ||
        (ctx = (struct net80211_vap *)load_ptr(
             (const uint8_t *)node +
             offsetof(struct net80211_node, vap))) == NULL) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_output.c", 0xe7b);
        for (;;)
            ;
    }

    uint8_t *owe = sta_get_owe_data();
    uint8_t *nvs = (uint8_t *)g_wifi_nvs;
    const uint8_t *ssid = initial_nvs +
                          offsetof(struct wifi_nvs, sta_ssid);
    /* OWE transition: associate to the OWE half with its own SSID */
    if (nvs[offsetof(struct wifi_nvs, sta_owe)] != 0 &&
        nvs[offsetof(struct wifi_nvs, sta_minauth)] == 0 &&
        IC_BYTES[IC_STA_AUTHMODE] == NET80211_AUTH_WPA3_OWE &&
        assoc_memcmp(node->macaddr,
                     owe + offsetof(struct wifi_owe_transition_data, open_bssid), 6) == 0)
        ssid = owe + offsetof(struct wifi_owe_transition_data, owe_ssid_len);

    uint16_t cap = ieee80211_getcapinfo(node);
    uint32_t lora_size = ieee80211_vnd_lora_ie_size(NET80211_VND_IE_TYPE_ASSOC_REQ);
    uint32_t vendor_size = ieee80211_vnd_ie_size_part0(NET80211_VND_IE_TYPE_ASSOC_REQ);

    unsigned rate_count = ctx->rate_count;
    uint32_t base_size = rate_count < 8 ? rate_count + 46 : 54;
    uint32_t extra_rates = rate_count > 8 ? rate_count - 6 : 0;
    uint32_t size44 = optional_size(load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_ASSOC_REQ)));
    /* a WPS association-request IE replaces the WPA and RSN ones */
    const uint8_t *override_ie = load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPS_AR));
    uint32_t size52 = 0;
    uint32_t size56 = 0;
    if (override_ie == NULL) {
        size52 = optional_size(load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPA)));
        size56 = optional_size(load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_RSN)));
    }
    uint32_t size100 = optional_size(load_ptr((const uint8_t *)&g_ic + 100)); /* g_ic +0x64: unnamed IE pointer */
    uint32_t size64 = optional_size(override_ie);

    uint32_t mesh_size = 0;
    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0)
        mesh_size = mesh_ps_word() != 0 ? 71 + 39 : 71;

    const uint8_t *manufacturer =
        load_ptr(IC_BYTES + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_ASSOC_REQ));
    uint32_t manufacturer_size = 0;
    if (manufacturer != NULL && load32(manufacturer + 4) != 0)
        manufacturer_size = manufacturer[8] + 10;

    uint32_t callback_size =
        load32(IC_BYTES + offsetof(struct ieee80211com, wapi_cb)) != 0 ? 32 : 0;
    uint16_t capacity = (uint16_t)(
        lora_size + vendor_size + base_size + extra_rates +
        size44 + size52 + size56 + size100 + size64 +
        mesh_size + manufacturer_size + callback_size);

    if (IC_BYTES[IC_STA_AUTHMODE] == NET80211_AUTH_WPA3_OWE) {
        len_dh_ie = 37;
        capacity = (uint16_t)(capacity + 143);
    } else {
        capacity = (uint16_t)(capacity + 106);
    }

    int spectrum_mgmt = (cap & IEEE80211_CAPINFO_SPECTRUM_MGMT) != 0;
    capacity = (uint16_t)(capacity + (spectrum_mgmt ? 15 : 11));

    uint8_t *p;
    struct net80211_ebuf *eb = ieee80211_getmgtframe(
        &p, sizeof(struct net80211_frame), capacity);
    if (eb == NULL) {
        wifi_log(1, 64, 2, "m f assoc req l=%d\n",
                 (unsigned)capacity);
        return NULL;
    }

    uint8_t *body = p;
    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len),
            sizeof(struct net80211_frame));
    nvs = (uint8_t *)g_wifi_nvs;
    store16(body + offsetof(struct net80211_assoc_req_body, capinfo), cap);
    store16(body + offsetof(struct net80211_assoc_req_body, listen_interval),
            load16(nvs + offsetof(struct wifi_nvs, sta_lis_intval)));
    p = body + sizeof(struct net80211_assoc_req_body);
    if (subtype == IEEE80211_FC0_SUBTYPE_REASSOC_REQ) {
        assoc_memcpy(p, node->macaddr, 6);
        p = body + sizeof(struct net80211_reassoc_req_body);
    }

    uint8_t *ssid_ie = p;
    uint32_t ssid_len = load32(ssid);
    ssid_ie[0] = IEEE80211_ELEMID_SSID;
    ssid_ie[1] = (uint8_t)ssid_len;
    uint8_t *ssid_payload = ssid_ie + 2;
    if (ssid_len != 0)
        ssid_payload = assoc_memcpy(ssid_payload, ssid + 4, ssid_len);

    const uint8_t *rates = &node->rate_count;
    p = ieee80211_add_rates(ssid_payload + ssid_len, rates);

    /* The RSN IE goes in for the RSN authentication modes: bits clear in
       0xfffe984f are 4, 5, 7, 8, 9, 10, 13, 14 and 16 (WPA2/WPA3
       enterprise and PSK, CCKM, SHA-256, Suite B, FT-PSK, SAE-ext-key);
       OWE (15) only with nvs sta.owe; DPP and FT-SAE (17, 18) too. */
    unsigned mode = IC_BYTES[IC_STA_AUTHMODE];
    int use_ie56;
    if (mode <= NET80211_AUTH_WPA3_PSK_EXT_KEY) {
        use_ie56 = ((UINT32_C(0xfffe984f) >> mode) & 1u) == 0;
        if (!use_ie56 && mode == NET80211_AUTH_WPA3_OWE)
            use_ie56 = ((uint8_t *)g_wifi_nvs)[offsetof(struct wifi_nvs, sta_owe)] != 0;
    } else {
        use_ie56 = mode <= NET80211_AUTH_WPA3_FT_SAE;
    }
    if (use_ie56) {
        const uint8_t *ie = load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_RSN));
        if (ie != NULL && load32(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPS_AR)) == 0)
            p = copy_stored_ie(p, ie);
    }

    if (spectrum_mgmt)
        p = ieee80211_add_supportedchannels(p, node);
    p = ieee80211_add_xrates(p, rates);

    if ((load32((const uint8_t *)ctx +
                offsetof(struct net80211_vap, flags_ht)) & IEEE80211_FHT_HT) != 0 &&
        (load32((const uint8_t *)node +
                offsetof(struct net80211_node, flags)) &
         (NET80211_NODE_F_HT | IEEE80211_NODE_HTCOMPAT)) != 0 &&
        ieee80211_is_ht_cipher())
        p = ieee80211_add_htcap(p, node);

    if (sta_is_bss_max_idle_enabled()) {
        uint32_t keep_alive = ic_get_keep_alive_time();
        store16((uint8_t *)ctx +
                    offsetof(struct net80211_vap, max_idle_period),
                (uint16_t)(keep_alive / 1000000u));
        if (keep_alive >= 1000000u)
            p = ieee80211_add_bss_max_idle(p, node);
    }

    if (esp_wifi_sta_prof_is_wpa_internal()) {
        const uint8_t *ie = load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPA));
        if (ie != NULL && load32(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPS_AR)) == 0)
            p = copy_stored_ie(p, ie);
    }

    /* WAPI: dot11_authmode 7, or authmode WAPI_PSK/WAPI_CERT (11, 12); the
       wapi_cb table's +8 slot writes the WAPI IE and returns its length */
    if (IC_BYTES[IC_STA_DOT11_AUTHMODE] == 7 ||
        (uint8_t)(IC_BYTES[IC_STA_AUTHMODE] - NET80211_AUTH_WAPI_PSK) <= 1) {
        const uint8_t *hooks = load_ptr(IC_BYTES + offsetof(struct ieee80211com, wapi_cb));
        if (hooks != NULL) {
            uintptr_t entry = load32(hooks + 8);
            if (entry != 0) {
                uint32_t added = ((uint32_t (*)(uint8_t *))entry)(p);
                p = (uint8_t *)((uintptr_t)p + added);
            }
        }
    }

    if (IC_BYTES[IC_STA_AUTHMODE] == NET80211_AUTH_WPA3_OWE &&
        ((uint8_t *)g_wifi_nvs)[offsetof(struct wifi_nvs, sta_owe)] != 0)
        p = ieee80211_add_dh_param(p);

    if ((load32((const uint8_t *)ctx +
                offsetof(struct net80211_vap, flags)) & NET80211_VAP_F_WME) != 0 &&
        (load32((const uint8_t *)node +
                offsetof(struct net80211_node, flags)) & NET80211_NODE_F_QOS) != 0)
        p = (uint8_t *)assoc_memcpy(p, wme_info, sizeof wme_info)
            + sizeof wme_info;

    if ((load32((const uint8_t *)ctx +
                offsetof(struct net80211_vap, flags_ht)) & IEEE80211_FHT_VENDOR_HT) != 0 &&
        (load32((const uint8_t *)node +
                offsetof(struct net80211_node, flags)) &
         (NET80211_NODE_F_HT | IEEE80211_NODE_HTCOMPAT)) != 0)
        p = ieee80211_add_htcap_vendor(p, node);

    const uint8_t *appie = load_ptr((const uint8_t *)&g_ic + 100); /* g_ic +0x64 */
    if (appie != NULL)
        p = add_appie(p, appie);

    p = ieee80211_add_assoc_req_ies(p, &g_ic);
    p = ieee80211_add_extcap(p, node);

    appie = load_ptr(IC_BYTES + NET80211_IC_APPIE(NET80211_APPIE_WPS_AR));
    if (appie != NULL && load32(g_misc_nvs + 8) == 2)
        p = add_appie(p, appie);

    if (load32((const uint8_t *)&g_ic +
               offsetof(struct ieee80211com, mesh_enabled)) != 0) {
        _Alignas(4) uint8_t mac[6] = {0};
        wifi_get_macaddr(0, mac);
        uint8_t *next = ((uint8_t *(*)(uint8_t *, uint8_t *))mesh_slot(60))(
            p, mac);
        uint32_t mesh_ps = mesh_ps_word();
        p = next;
        if (mesh_ps != 0)
            p = ((uint8_t *(*)(uint32_t, uint8_t *, uint8_t *))mesh_slot(72))(
                0, p, mac);
    }

    manufacturer = load_ptr(IC_BYTES + NET80211_IC_USER_IE(NET80211_VND_IE_TYPE_ASSOC_REQ));
    if (manufacturer != NULL) {
        uint32_t data = load32(manufacturer + 4);
        if (data != 0)
            p = ieee80211_add_ie_vendor_esp_manufacturer(
                p, manufacturer + 1, data, manufacturer[8]);
    }

    p = ieee80211_vnd_lora_ie_set(p, NET80211_VND_IE_TYPE_ASSOC_REQ);
    p = ieee80211_vnd_ie_set(p, NET80211_VND_IE_TYPE_ASSOC_REQ);

    const uint8_t *storage = load_ptr(
        (const uint8_t *)eb + offsetof(struct net80211_ebuf, desc));
    uint16_t header_len = load16(
        (const uint8_t *)eb + offsetof(struct net80211_ebuf, hdr_len));
    uintptr_t frame_body =
        (uintptr_t)load32(storage + offsetof(struct net80211_lldesc, buf)) +
        header_len;
    uint16_t body_len = (uint16_t)((uintptr_t)p - frame_body);
    store16((uint8_t *)eb + offsetof(struct net80211_ebuf, len), body_len);

    if (body_len > capacity) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_output.c", 0xf7a);
        for (;;)
            ;
    }

    return eb;
}
