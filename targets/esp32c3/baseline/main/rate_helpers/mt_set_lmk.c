/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"
#include "net80211/crypto.h"

extern uint8_t ccmp[];

extern void *mt_memset(void *, int, size_t) __asm__("memset");
extern void *mt_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern unsigned mt_get_key_idx(void *) __asm__("mt_get_key_idx.constprop.0");
extern void ieee80211_mt_key_set_mask(unsigned, unsigned);
extern int esp_wifi_sta_pmf_enabled(void);
extern int wifi_ap_pmf_enabled(void);
extern void ic_set_key(unsigned, unsigned, unsigned, uint8_t *,
                       unsigned, uint8_t *, unsigned, unsigned, unsigned);

static int mt_set_lmk_impl(struct mt_peer *, const uint8_t *, unsigned)
    __asm__("mt_set_lmk_impl")
    __attribute__((__used__, __noinline__, __noclone__));

/*
 * Install the peer's LMK. Unless reuse is set, the key slot is reset and a
 * new hardware key index allocated first. The LMK is kept encrypted with the
 * PMK (g_mt.pmk) in the slot and handed to ic_set_key() as CCMP.
 */
static int mt_set_lmk_impl(struct mt_peer *peer, const uint8_t *lmk, unsigned reuse)
{
    if (reuse == 0) {
        struct mt_key *key = peer->key;
        key->len_flags = 0x0310;     /* key_len 16, key_id 3 */
        void *cleared = mt_memset(key, 0, offsetof(struct mt_key, lmk));
        peer->key->cipher = ccmp;

        unsigned index = mt_get_key_idx(cleared);
        if (index == 0xffffu)
            return ESP_ERR_ESPNOW_FULL;

        ieee80211_mt_key_set_mask(peer->ifidx, index);
        key = peer->key;
        key->key_index = (uint16_t)index;
        key->hw_key_index = (uint8_t)index;
    }

    int (*encrypt)(const unsigned char *, const unsigned char *,
                   unsigned char *, int) = wpa_crypto_funcs.aes_128_encrypt;
    _Alignas(4) uint8_t zero[16] = {0};
    struct mt_key *key = peer->key;

    if (encrypt != NULL) {
        uint8_t *stored = key->lmk;
        mt_memcpy(stored, lmk, sizeof key->lmk);
        if (encrypt(g_mt.pmk, zero, stored, ESP_NOW_KEY_LEN) != 0) {
            struct wifi_osi_funcs *osi = g_osi_funcs_p;
            if (osi != NULL && osi->_log_write != NULL) {
                static const char tag[] = ESPNOW_TAG;
                void (*log_write)(unsigned int, const char *, const char *, ...) =
                    osi->_log_write;
                uint32_t timestamp = osi->_log_timestamp();
                log_write(1, tag, "E (%d) %s: Encryption Failed\n",
                          (int32_t)timestamp, tag);
            }
            mt_memset(stored, 0, sizeof key->lmk);
        }
    }

    /* The last-but-one ic_set_key() argument is "PMF off" for the interface. */
    unsigned flags = 1;
    unsigned iface = peer->ifidx;
    if (iface == WIFI_IF_STA)
        flags = (esp_wifi_sta_pmf_enabled() == 0);
    else if (iface == WIFI_IF_AP)
        flags = (uint8_t)(wifi_ap_pmf_enabled() ^ 1);

    key = peer->key;
    ic_set_key(peer->ifidx, 3, key->key_id, peer->peer_addr, key->hw_key_index,
               key->lmk, key->key_len, flags, 0);
    return ESP_OK;
}

/* The retail entry point consumes incoming a2 despite its two-argument
 * declaration. Tail-transfer without changing the incoming registers. */
__attribute__((__naked__))
int mt_set_lmk(uint8_t *peer, uint8_t *lmk)
{
    __asm__("tail mt_set_lmk_impl");
}
