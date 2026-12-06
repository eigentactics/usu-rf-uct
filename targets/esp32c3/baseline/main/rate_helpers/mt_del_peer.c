/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern void mt_clear_lmk(struct mt_peer *peer);
extern int peer_memcmp(const void *, const void *, size_t) __asm__("memcmp");

int mt_del_peer(const uint8_t *address)
{
    if (address == NULL) {
        static const char tag[] = ESPNOW_TAG;
        struct wifi_osi_funcs *osi = g_osi_funcs_p;

        if (osi != NULL) {
            void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
            if (log != NULL) {
                uint32_t timestamp = osi->_log_timestamp();
                log(1, tag, "E (%d) %s: Peer address is NULL\n",
                    (int)timestamp, tag);
            }
        }
        return ESP_ERR_ESPNOW_ARG;
    }

    struct mt_peer *head = g_mt.head;
    struct mt_peer *peer = head;

    for (;;) {
        if (peer == NULL)
            return ESP_ERR_ESPNOW_NOT_FOUND;
        if (peer_memcmp(peer->peer_addr, address, ESP_NOW_ETH_ALEN) == 0)
            break;
        peer = peer->next;
    }

    /* Unlink. A single-entry list is recognised by tail == head. */
    struct mt_peer *tail = g_mt.tail;
    if (tail == head) {
        g_mt.tail = NULL;
        g_mt.head = NULL;
    } else if (peer == head) {
        struct mt_peer *next = peer->next;
        g_mt.head = next;
        next->prev = NULL;
    } else {
        struct mt_peer *prev = peer->prev;
        if (peer == tail) {
            g_mt.tail = prev;
            prev->next = NULL;
        } else {
            struct mt_peer *next = peer->next;
            prev->next = next;
            next->prev = prev;
        }
    }

    if (g_mt.fetch_cursor == peer)
        g_mt.fetch_cursor = peer->next;

    if (peer->key != NULL) {
        mt_clear_lmk(peer);
        struct wifi_osi_funcs *osi = g_osi_funcs_p;
        osi->_free(peer->key);
        g_mt.encrypt_num--;
    }

    struct esp_now_rate_config *rate_config = peer->rate_config;
    if (rate_config != NULL)
        g_osi_funcs_p->_free(rate_config);

    g_osi_funcs_p->_free(peer);
    g_mt.peer_num--;
    return ESP_OK;
}
