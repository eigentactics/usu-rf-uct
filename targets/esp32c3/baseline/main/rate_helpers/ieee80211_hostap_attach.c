/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wpa_funcs.h"

/* Unsized byte aliases preserve the retail -Os instruction schedule. */
extern uint8_t hostap_attach_ic[] __asm__("g_ic");
extern uint8_t *hostap_attach_nvs __asm__("g_wifi_nvs");
extern const uint8_t *g_osi_funcs_p;
extern uint32_t BcnIntvl;
extern uint8_t beacon_timer[20];
extern uint8_t g_beacon_eb_allocated;
extern void *g_beacon_eb[2];
extern uint8_t g_beacon_idx;
extern uint8_t tim_offset;

extern void hostap_delete_ptk(void);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int wifi_get_macaddr(uint32_t, uint8_t *);
extern void ieee80211_gpsq_init(void *);
extern void ieee80211_hostapd_beacon_txcb(void);
extern void ieee80211_hostapd_ps_txcb(uint8_t *);
extern void ic_register_tx_cb(void *, uint32_t, uint32_t);
extern void *ieee80211_beacon_alloc(void *, void *);
extern void ieee80211_hostap_send_beacon(void *);
extern void ic_reset_tbtt(void);
extern uint32_t ic_get_next_tbtt(void);

_Static_assert(sizeof(void *) == 4 && sizeof(uintptr_t) == 4,
               "This implementation requires the pinned RV32 ILP32 ABI");

/* The disassembly uses aligned word and halfword accesses to opaque objects. */
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static uint32_t load32(const void *base, unsigned offset)
{
    return *(const alias_u32 *)((const uint8_t *)base + offset);
}

static void store32(void *base, unsigned offset, uint32_t value)
{
    *(alias_u32 *)((uint8_t *)base + offset) = value;
}

static uint8_t *load_ptr(const void *base, unsigned offset)
{
    return (uint8_t *)(uintptr_t)load32(base, offset);
}

typedef void *(*hostap_init_fn)(void);
typedef void (*timer_unary_fn)(void *);
typedef void (*timer_setfn_fn)(void *, void *, void *);
typedef void (*timer_arm_fn)(void *, uint32_t, int);

/*
 * The listing identifies .LANCHOR18, .LANCHOR19, and .LANCHOR20 but
 * does not supply their bytes. The three diagnostic formats below
 * are substitutes; exact log text requires the original literals.
 */
void ieee80211_hostap_attach(uint8_t *ic)
{
    uint8_t *ap =
        load_ptr(ic, offsetof(struct ieee80211com, ap_vif));
    uint8_t *bss =
        load_ptr(ap, offsetof(struct net80211_vap, nodes));
    _Alignas(4) uint8_t mac[6];
    _Alignas(4) uint8_t beacon_offsets[60];

    hostap_delete_ptk();

    unsigned mode =
        hostap_attach_nvs[offsetof(struct wifi_nvs, ap_authmode)];
    if (mode <= 9 && ((732u >> mode) & 1u) != 0) {
        uint8_t *global_ap =
            load_ptr(hostap_attach_ic,
                     offsetof(struct ieee80211com, ap_vif));

        if (global_ap != 0) {
            uint32_t flags =
                load32(global_ap, offsetof(struct net80211_vap, flags));
            uint8_t *global_bss =
                load_ptr(global_ap,
                         offsetof(struct net80211_vap, nodes));
            store32(global_ap, offsetof(struct net80211_vap, flags),
                    flags | NET80211_VAP_F_PRIVACY);
            global_ap[offsetof(struct net80211_vap, dot11_authmode)] =
                NET80211_DOT11_AUTH_8021X;
            store32(global_bss, offsetof(struct net80211_node, flags),
                    load32(global_bss,
                           offsetof(struct net80211_node, flags)) |
                        NET80211_NODE_F_CONNECTED);
        }

        const uint8_t *wpa =
            load_ptr(hostap_attach_ic,
                     offsetof(struct ieee80211com, wpa_cb));
        if (wpa == 0) {
            wifi_log(1, 0x800, 1, "%s %d\n",
                     "ieee80211_hostap.c", 474);
            for (;;) {
            }
        }
        if (load32(global_ap,
                   offsetof(struct net80211_vap, hostap_priv)) != 0) {
            wifi_log(1, 0x800, 1, "%s %d\n",
                     "ieee80211_hostap.c", 475);
            for (;;) {
            }
        }

        hostap_init_fn init =
            (hostap_init_fn)(uintptr_t)load32(
                wpa, offsetof(struct wpa_funcs, wpa_ap_init));
        void *wpa_ctx = init();
        store32(global_ap, offsetof(struct net80211_vap, hostap_priv),
                (uint32_t)(uintptr_t)wpa_ctx);
    }

    (void)wifi_get_macaddr(1, mac);
    ieee80211_gpsq_init(ap + offsetof(struct net80211_vap, ps_sta_count));
    *(alias_u16 *)(ic + offsetof(struct ieee80211com, aid_bitmap)) = 0;
    store32(ap, offsetof(struct net80211_vap, state), NET80211_S_RUN);
    ic_register_tx_cb((void *)ieee80211_hostapd_beacon_txcb, 4, 0);
    ic_register_tx_cb((void *)ieee80211_hostapd_ps_txcb, 12, 0);

    if (g_beacon_eb_allocated == 0) {
        g_beacon_idx = 0;
        g_beacon_eb[0] = ieee80211_beacon_alloc(bss, beacon_offsets);

        g_beacon_idx = 1;
        void *second = ieee80211_beacon_alloc(bss, beacon_offsets);
        unsigned idx = g_beacon_idx;
        g_beacon_eb[1] = second;
        g_beacon_eb_allocated = 1;

        const void *eb = g_beacon_eb[idx];
        uint32_t tim = load32(beacon_offsets, 12);
        const void *desc =
            load_ptr(eb, offsetof(struct net80211_ebuf, txdesc));
        const void *buf =
            load_ptr(eb, offsetof(struct net80211_ebuf, desc));
        uint32_t header_len = (load32(desc, 0) & 0x40000u) ? 32u : 24u;
        tim_offset = (uint8_t)(tim - (load32(buf, 4) + header_len));
    }

    if (g_beacon_eb[0] == 0 || g_beacon_eb[1] == 0)
        wifi_log(1, 0x20040, 2, "b a f\n");

    ((timer_unary_fn)(uintptr_t)load32(g_osi_funcs_p, 228))(beacon_timer);
    ((timer_unary_fn)(uintptr_t)load32(g_osi_funcs_p, 232))(beacon_timer);
    ((timer_setfn_fn)(uintptr_t)load32(g_osi_funcs_p, 236))(
        beacon_timer, (void *)ieee80211_hostap_send_beacon, 0);

    ic_reset_tbtt();
    uint32_t interval = ic_get_next_tbtt();
    BcnIntvl = interval;
    ((timer_arm_fn)(uintptr_t)load32(g_osi_funcs_p, 224))(
        beacon_timer, interval, 0);
}
