/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

#include "net80211/frame.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

/* Byte views: retail .bss.g_ic is 4-aligned. */
extern uint8_t extcap_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern uint8_t *extcap_nvs __asm__("g_wifi_nvs");

#define IC(f) offsetof(struct ieee80211com, f)
extern int ftm_is_initiator_supported(void);
extern int ftm_is_responder_supported(void);
extern void wifi_log(int, int, int, const char *, ...);

/* Use a separate C name so the compiler retains the external memcpy call. */
extern void *extcap_memcpy(void *, const void *, size_t) __asm__("memcpy");

static inline __attribute__((always_inline)) uint32_t extcap_load_le32(const uint8_t *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

uint8_t *ieee80211_add_extcap(uint8_t *out, uint8_t *node)
{
    /* element ID, length 9, then capability octets 0..8 at ie[2..10] */
    uint8_t ie[11] = {IEEE80211_ELEMID_EXTCAP, 9};
    int emit = 0;

    if (node == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_output.c", 0xce5);
        for (;;) {
        }
    }

    const uint32_t iface = extcap_load_le32(node);

    if (extcap_load_le32(extcap_ic + IC(ap_vif)) == iface &&
        ftm_is_responder_supported()) {
        ie[2 + 8] = IEEE80211_EXTCAP8_FTM_RESPONDER;
        emit = 1;
    }

    if (extcap_load_le32(extcap_ic + IC(sta_vif)) == iface &&
        ftm_is_initiator_supported()) {
        ie[2 + 8] |= IEEE80211_EXTCAP8_FTM_INITIATOR;
        emit = 1;
    }

    if (extcap_load_le32(extcap_ic + IC(ht2040_flags)) & NET80211_IC_HT2040_COEX_ENABLED) {
        ie[2 + 0] = IEEE80211_EXTCAP0_2040_COEX;
        emit = 1;
    }

    /* the SoftAP on 2.4 GHz with ap_phybw 2 (WIFI_BW_HT40) */
    if (extcap_load_le32(extcap_ic + IC(ap_vif)) == iface && extcap_ic[IC(ap_phybw)] == 2) {
        ie[2 + 0] = IEEE80211_EXTCAP0_2040_COEX;
        emit = 1;
    }

    if (extcap_nvs[offsetof(struct wifi_nvs, sta_btm_e)] != 0) {
        ie[2 + 2] = IEEE80211_EXTCAP2_BSS_TRANSITION;
        emit = 1;
    }

    if (!emit)
        return out;

    extcap_memcpy(out, ie, sizeof ie);
    return out + sizeof ie;
}
