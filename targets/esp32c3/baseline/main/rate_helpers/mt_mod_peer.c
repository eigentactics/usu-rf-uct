/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>

#include "espnow/espnow.h"

extern unsigned mt_get_key_idx(void)
    __asm__("mt_get_key_idx.constprop.0");
extern void mt_clear_lmk(struct mt_peer *peer);
extern int mt_set_lmk(struct mt_peer *peer, const uint8_t *lmk, int reuse);

static void mt_mod_peer_log(struct wifi_osi_funcs *osi, const char *format)
{
    static const char tag[] = ESPNOW_TAG;

    if (osi != NULL) {
        void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;

        if (log != NULL) {
            unsigned timestamp = osi->_log_timestamp();
            log(1, tag, format, timestamp, tag);
        }
    }
}

int mt_mod_peer(const struct esp_now_peer_info *info)
{
    struct mt_peer *peer;
    uint32_t ifidx;

    if (info == NULL) {
        mt_mod_peer_log(g_osi_funcs_p, "E (%d) %s: Peer is NULL\n");
        return ESP_ERR_ESPNOW_ARG;
    }

    peer = g_mt.head;
    while (peer != NULL) {
        if (memcmp(peer->peer_addr, info->peer_addr, ESP_NOW_ETH_ALEN) == 0)
            break;
        peer = peer->next;
    }
    if (peer == NULL)
        return ESP_ERR_ESPNOW_NOT_FOUND;

    ifidx = info->ifidx;
    if (peer->key != NULL) {
        /* Encrypted peer: a new interface needs a fresh hardware key index. */
        int reuse = 1;

        if ((uint32_t)peer->ifidx != ifidx) {
            if (mt_get_key_idx() == 0xffffu)
                return ESP_ERR_ESPNOW_FULL;

            mt_clear_lmk(peer);
            peer->ifidx = (uint8_t)info->ifidx;
            reuse = 0;
        }

        peer->channel = info->channel;
        peer->priv = info->priv;

        if (info->encrypt)
            return mt_set_lmk(peer, info->lmk, reuse);

        /* Encryption turned off: drop the key slot. */
        mt_clear_lmk(peer);
        {
            struct wifi_osi_funcs *osi = g_osi_funcs_p;
            struct mt_key *key = peer->key;
            int32_t count;

            osi->_free(key);
            count = g_mt.encrypt_num;
            peer->key = NULL;
            g_mt.encrypt_num = count - 1;
        }
        return ESP_OK;
    }

    peer->ifidx = (uint8_t)ifidx;
    peer->channel = info->channel;
    peer->priv = info->priv;

    if (info->encrypt) {
        /* Encryption turned on: allocate a key slot. */
        int32_t count = g_mt.encrypt_num;
        int32_t limit = g_wifi_menuconfig.espnow_max_encrypt_num;
        struct wifi_osi_funcs *osi = g_osi_funcs_p;
        struct mt_key *key;

        if (count >= limit) {
            mt_mod_peer_log(osi, "E (%d) %s: Encrypt peer is full\n");
            return ESP_ERR_ESPNOW_FULL;
        }

        key = osi->_wifi_malloc(sizeof *key);
        peer->key = key;
        if (key == NULL) {
            mt_mod_peer_log(g_osi_funcs_p, "E (%d) %s: malloc key fail\n");
            return ESP_ERR_ESPNOW_NO_MEM;
        }

        memset(key, 0, sizeof *key);
        g_mt.encrypt_num++;
        return mt_set_lmk(peer, info->lmk, 0);
    }

    return ESP_OK;
}
