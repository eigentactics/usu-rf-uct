/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *gWapiSm;
extern void **g_osi_funcs_p;

extern int wifi_get_macaddr(int interface, uint8_t *mac);
extern void wapi_sm_set_own_addr(void *sm, const uint8_t *mac);
extern void ieee80211_register_wapi_cb(void *callbacks);

/* These symbols are stored as callback addresses, not called here. */
typedef void (*callback_t)(void);

extern void wapi_sm_rx_pkt(void);
extern void wapi_parse_wapi_ie(void);
extern void wapi_set_assoc_wapi_ie(void);
extern void wapi_set_ap_wapi_ie(void);
extern void wapi_set_bssid(void);
extern void wapi_sm_notify_assoc(void);
extern void wapi_derive_base_key(void);
extern void wapi_get_bssid(void);
extern void wapi_sm_ether_send(void);
extern void wapi_set_key(void);

/* Keep the external calls even when the compiler recognizes memset. */
extern void *wapi_init_memset(void *, int, size_t) __asm__("memset");

typedef void *(*alloc_fn)(size_t);
typedef void (*free_fn)(void *);

_Static_assert(sizeof(void *) == 4 && sizeof(callback_t) == 4,
               "wapi_sm_init requires the RV32 ILP32 layout");

static void *osi_alloc(size_t size)
{
    return ((alloc_fn)g_osi_funcs_p[372 / 4])(size);
}

static void osi_free(void *ptr)
{
    ((free_fn)g_osi_funcs_p[176 / 4])(ptr);
}

static void store_word(unsigned char *base, size_t offset, uint32_t value)
{
    *(uint32_t *)(base + offset) = value;
}

int wapi_sm_init(void)
{
    callback_t *callbacks = osi_alloc(28);
    if (callbacks == NULL)
        return -1;

    unsigned char *sm = osi_alloc(428);
    if (sm == NULL) {
        osi_free(callbacks);
        return -2;
    }

    unsigned char *ctx = osi_alloc(16);
    *(void **)sm = ctx;
    if (ctx == NULL) {
        osi_free(callbacks);
        osi_free(sm);
        return -3;
    }

    callbacks[0] = wapi_sm_rx_pkt;
    callbacks[1] = wapi_parse_wapi_ie;
    callbacks[2] = wapi_set_assoc_wapi_ie;
    callbacks[3] = wapi_set_ap_wapi_ie;
    callbacks[4] = wapi_set_bssid;
    callbacks[5] = wapi_sm_notify_assoc;
    callbacks[6] = wapi_derive_base_key;

    *(callback_t *)(ctx + 8) = wapi_get_bssid;
    *(callback_t *)(ctx + 12) = wapi_sm_ether_send;
    *(callback_t *)(ctx + 4) = wapi_set_key;

    uint8_t mac[6];
    (void)wifi_get_macaddr(0, mac);
    wapi_sm_set_own_addr(sm, mac);

    store_word(sm, 216, 0);
    store_word(sm, 220, 0);
    wapi_init_memset(sm + 304, 0, 16);
    wapi_init_memset(sm + 320, 0, 16);
    wapi_init_memset(sm + 12, 0, 192);
    wapi_init_memset(sm + 336, 0, 32);

    void *old296 = *(void **)(sm + 296);
    if (old296 != NULL)
        osi_free(old296);

    void *old288 = *(void **)(sm + 288);
    *(void **)(sm + 296) = NULL;
    store_word(sm, 300, 0);
    store_word(sm, 384, 0);
    if (old288 != NULL)
        osi_free(old288);

    *(void **)(sm + 288) = NULL;
    store_word(sm, 292, 0);
    wapi_init_memset(sm + 256, 0, 32);
    wapi_init_memset(sm + 224, 0, 32);

    store_word(sm, 4, 1);
    store_word(sm, 368, 0);
    store_word(sm, 408, 0);
    store_word(sm, 412, 0);
    wapi_init_memset(sm + 416, 0, 12);

    gWapiSm = sm;
    ieee80211_register_wapi_cb(callbacks);
    return 0;
}
