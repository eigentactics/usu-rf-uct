/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/crypto.h"
#include "net80211/ic.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern uint8_t wep[], tkip[], ccmp[], gcmp[], sms4[];

extern void ieee80211_set_sta_gtk_index(uint8_t, uint8_t);
extern void ppClearRxFragment(void);
extern void ic_del_key(int);
extern uint8_t ieee80211_get_spp(uint32_t, const uint8_t *);
extern void ic_set_key(uint32_t, uint8_t, uint8_t, const uint8_t *,
                       uint8_t, void *, uint8_t, uint32_t, uint32_t);
extern void wifi_init_key(uint8_t *);
extern int ieee80211_set_key(uint32_t, void *);

typedef void *(*pp_copy_fn)(void *, const void *, size_t);

static void pp_store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

/*
 * The key record handed to ieee80211_set_key() is a struct net80211_key
 * plus the key material: hardware index (u16, byte-wise) at +0, replay
 * counters, transmit PN, cipher descriptor, the key length at +0xa4 and
 * the material in key_data.
 */
int ppInstallKey(int alg, uint8_t *addr, int key_index, int mode,
                 uint8_t *seq, size_t seq_len, uint8_t *material,
                 size_t material_len, int hw_index)
{
    (void)seq_len;

    if (hw_index <= 1)
        ieee80211_set_sta_gtk_index((uint8_t)key_index, (uint8_t)hw_index);

    if (mode != 2) {
        ic_del_key(hw_index);
        uint32_t flag = g_ic.sta_security.pmf_config == 0;
        uint32_t spp = ieee80211_get_spp(0, addr) != 0;
        ic_set_key(0, (uint8_t)alg, (uint8_t)key_index, addr,
                   (uint8_t)hw_index, material, (uint8_t)material_len,
                   flag, spp);
        if (mode == 0)
            return 0;
    }

    ppClearRxFragment();
    uint8_t *key = g_osi_funcs_p->_wifi_malloc(material_len + sizeof(struct net80211_key));
    struct net80211_key *record = (struct net80211_key *)key;
    if (key == NULL)
        return ESP_ERR_NO_MEM;

    wifi_init_key(key);
    (void)ieee80211_set_key((uint8_t)hw_index, key);
    pp_store_le32(record->reserved_a4, (uint32_t)material_len);

    /* Keep the original external memcpy calls, including fixed-size copies. */
    pp_copy_fn volatile copy = memcpy;
    copy(record->key_data, material, material_len);

    const uint8_t *cipher = NULL;
    switch (alg) {
    case 1:
    case 5:
        cipher = wep;
        break;
    case 2:
        cipher = tkip;
        break;
    case 3:
        cipher = ccmp;
        break;
    case 4:
        cipher = sms4;
        break;
    case 9:
        cipher = gcmp;
        break;
    default:
        break;
    }

    if (cipher != NULL)
        pp_store_le32((uint8_t *)&record->cipher, (uint32_t)(uintptr_t)cipher);

    if (alg == 4) {
        /* SMS4: every replay counter starts at the given sequence. */
        for (uint8_t *dst = (uint8_t *)record->replay;
             dst != (uint8_t *)&record->tx_pn; dst += sizeof(struct net80211_pn))
            copy(dst, seq, 8);
    }

    uint16_t index = (uint16_t)hw_index;
    key[0] = (uint8_t)index;
    key[1] = (uint8_t)(index >> 8);
    copy(&record->tx_pn, seq, 8);
    return 0;
}
