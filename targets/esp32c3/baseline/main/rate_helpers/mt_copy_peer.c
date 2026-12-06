/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"
#include "net80211/crypto.h"

extern void *mt_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *mt_memset(void *, int, size_t) __asm__("memset");

/*
 * Fill the public peer description from a list entry. An encrypted peer's
 * LMK is stored encrypted with the PMK (g_mt.pmk) and decrypted here.
 */
void mt_copy_peer(struct esp_now_peer_info *dst, const struct mt_peer *src)
{
    static const char tag[] = ESPNOW_TAG;
    static const char format[] = "E (%d) %s: Decryption Failed\n";

    dst->channel = src->channel;
    const struct mt_key *has_key = src->key;
    dst->encrypt = has_key != NULL;
    dst->ifidx = src->ifidx;
    mt_memcpy(dst->peer_addr, src->peer_addr, sizeof dst->peer_addr);

    if (has_key != NULL) {
        int (*decrypt)(const unsigned char *, const unsigned char *,
                       unsigned char *, int) = wpa_crypto_funcs.aes_128_decrypt;
        _Alignas(uint32_t) uint8_t iv[16] = {0};
        const struct mt_key *key_slot = src->key;

        if (decrypt != NULL) {
            uint8_t *key = dst->lmk;
            mt_memcpy(key, key_slot->lmk, sizeof dst->lmk);

            if (wpa_crypto_funcs.aes_128_decrypt(g_mt.pmk, iv, key,
                                                 ESP_NOW_KEY_LEN) != 0) {
                struct wifi_osi_funcs *osi = g_osi_funcs_p;
                if (osi != NULL) {
                    void (*log_write)(unsigned int, const char *, const char *, ...) =
                        osi->_log_write;
                    if (log_write != NULL) {
                        uint32_t (*timestamp)(void) = osi->_log_timestamp;
                        log_write(1, tag, format, (int)timestamp(), tag);
                    }
                }
                mt_memset(key, 0, sizeof dst->lmk);
            }
        }
    }

    dst->priv = src->priv;
}
