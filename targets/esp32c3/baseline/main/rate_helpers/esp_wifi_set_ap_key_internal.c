/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern uint8_t wep[], tkip[], ccmp[], gcmp[];

extern int ieee80211_set_gtk(const uint8_t *, uint8_t);
extern uint8_t ieee80211_get_ptk(const uint8_t *);
extern void ic_del_key(int);
extern void ic_del_ptk_and_gtk_alg(uint32_t);
extern uint8_t ieee80211_get_spp(uint32_t, const uint8_t *);
extern void ic_set_key(uint32_t, uint8_t, uint8_t, const uint8_t *,
                       uint8_t, void *, uint8_t, uint32_t, uint32_t);
extern void ppClearRxFragment(void);
extern void wifi_init_key(uint8_t *);
extern int ieee80211_set_key(uint32_t, void *);

/* Fields of the key record (see ppInstallKey). */
typedef uint8_t *cipher_ptr_field __attribute__((__may_alias__));
typedef uint16_t u16_field __attribute__((__may_alias__));
typedef uint32_t u32_field __attribute__((__may_alias__));

int esp_wifi_set_ap_key_internal(int alg, const uint8_t *addr, int key_idx,
                                uint8_t *key, size_t key_len)
{
    const int is_wep = ((uint32_t)alg & ~UINT32_C(4)) == UINT32_C(1);
    uint8_t hw_idx;

    if (addr[0] & 1u) {
        hw_idx = (uint8_t)((uint32_t)key_idx + 1u);
        (void)ieee80211_set_gtk(addr, hw_idx);
    } else if (is_wep) {
        hw_idx = (uint8_t)((uint32_t)key_idx + 8u);
    } else {
        hw_idx = ieee80211_get_ptk(addr);
    }

    if (alg == 0) {
        ic_del_key(hw_idx);

        void **slot = &g_ic.keys[hw_idx];
        void *old_key = *slot;
        if (old_key != NULL) {
            g_osi_funcs_p->_free(old_key);
            *slot = NULL;
        }

        ic_del_ptk_and_gtk_alg(1);
        return 0;
    }

    _Alignas(16) uint8_t hw_key[32];
    /* Keep the copies as external calls, including the fixed-size copies. */
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

    if (alg == 2) {
        copy_bytes(hw_key, key, 16);
        copy_bytes(hw_key + 16, key + 24, 8);
        copy_bytes(hw_key + 24, key + 16, 8);
    } else {
        copy_bytes(hw_key, key, key_len);
    }

    uint32_t spp = ieee80211_get_spp(1, addr) != 0;
    ic_set_key(1, (uint8_t)alg, (uint8_t)key_idx, addr, hw_idx,
               hw_key, (uint8_t)key_len, 1, spp);
    ppClearRxFragment();

    uint8_t *entry = g_osi_funcs_p->_wifi_malloc(key_len + 168u);
    if (entry == NULL)
        return ESP_ERR_NO_MEM;

    wifi_init_key(entry);

    if (alg == 2) {
        *(cipher_ptr_field *)(entry + 160) = tkip;
        *(u32_field *)(entry + 152) = 1;
        *(u32_field *)(entry + 156) = 0;
    } else if (alg == 3) {
        *(cipher_ptr_field *)(entry + 160) = ccmp;
    } else if (alg == 9) {
        *(cipher_ptr_field *)(entry + 160) = gcmp;
    } else if (is_wep) {
        *(cipher_ptr_field *)(entry + 160) = wep;
    }

    *(u16_field *)entry = hw_idx;
    *(u32_field *)(entry + 164) = (uint32_t)key_len;
    copy_bytes(entry + 168, key, key_len);
    (void)ieee80211_set_key(hw_idx, entry);
    return 0;
}
