/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern int ieee80211_regdomain_check_channel(unsigned channel);
extern int mt_set_lmk(struct mt_peer *peer, const uint8_t *lmk, unsigned reuse);

/* Use the external calls even when the compiler recognizes these routines. */
extern void *mt_memset(void *, int, size_t) __asm__("memset");
extern void *mt_memcpy(void *, const void *, size_t) __asm__("memcpy");

static void mt_peer_log(struct wifi_osi_funcs *osi, unsigned level,
                        const char *format, int line)
{
    static const char tag[] = ESPNOW_TAG;
    void (*log_write)(unsigned, const char *, const char *, ...);
    unsigned timestamp;

    if (osi == NULL || osi->_log_write == NULL)
        return;

    log_write = osi->_log_write;
    timestamp = osi->_log_timestamp();
    if (line != 0)
        log_write(level, tag, format, timestamp, tag, "manatick.c", line);
    else
        log_write(level, tag, format, timestamp, tag);
}

/* These invariant failures are outside the valid peer-list states. */
static _Noreturn void mt_bad_peer_list(int line)
{
    mt_peer_log(g_osi_funcs_p, 1, "E (%d) %s: %s %d\n", line);
    for (;;)
        __asm__ __volatile__("");
}

static int mt_add_peer_invalid(const char *format)
{
    mt_peer_log(g_osi_funcs_p, 1, format, 0);
    return ESP_ERR_ESPNOW_ARG;
}

int mt_add_peer(const struct esp_now_peer_info *info)
{
    struct mt_peer *peer;
    struct wifi_osi_funcs *osi;
    unsigned channel;
    int exists;
    struct mt_peer *head;
    struct mt_peer *tail;

    if (info == NULL)
        return mt_add_peer_invalid("E (%d) %s: Peer is NULL\n");

    if (g_mt.peer_num >= ESP_NOW_MAX_TOTAL_PEER_NUM) {
        mt_peer_log(g_osi_funcs_p, 1, "E (%d) %s: Peer is full\n", 0);
        return ESP_ERR_ESPNOW_FULL;
    }

    /* Group bit of the first address octet. */
    if ((info->peer_addr[0] & 1u) != 0 && info->encrypt)
        return mt_add_peer_invalid("E (%d) %s: Do not support encryption for multicast address\n");

    channel = info->channel;
    if (channel != 0 && !ieee80211_regdomain_check_channel(channel))
        return mt_add_peer_invalid("E (%d) %s: Peer channel is not support, need to change channel\n");

    if (info->ifidx > WIFI_IF_AP)
        return mt_add_peer_invalid("E (%d) %s: Peer interface is invalid\n");

    exists = mt_is_peer_exist(info->peer_addr);
    osi = g_osi_funcs_p;
    if (exists) {
        mt_peer_log(osi, 2, "W (%d) %s: Peer exists. Please call API esp_now_mod_peer()!\n", 0);
        return ESP_ERR_ESPNOW_EXIST;
    }

    peer = osi->_wifi_malloc(sizeof *peer);
    if (peer == NULL) {
        mt_peer_log(g_osi_funcs_p, 1, "E (%d) %s: malloc peer fail\n", 0);
        return ESP_ERR_ESPNOW_NO_MEM;
    }
    mt_memset(peer, 0, sizeof *peer);

    if (info->encrypt) {
        int32_t count = g_mt.encrypt_num;
        int32_t limit = g_wifi_menuconfig.espnow_max_encrypt_num;
        struct mt_key *key;

        osi = g_osi_funcs_p;
        if (count >= limit) {
            mt_peer_log(osi, 1, "E (%d) %s: Peer is full\n", 0);
            g_osi_funcs_p->_free(peer);
            return ESP_ERR_ESPNOW_FULL;
        }

        key = osi->_wifi_malloc(sizeof *key);
        peer->key = key;
        if (key == NULL) {
            mt_peer_log(g_osi_funcs_p, 1, "E (%d) %s: malloc key fail\n", 0);
            g_osi_funcs_p->_free(peer);
            return ESP_ERR_ESPNOW_NO_MEM;
        }
        mt_memset(key, 0, sizeof *key);
    }

    peer->channel = info->channel;
    peer->ifidx = (uint8_t)info->ifidx;
    peer->priv = info->priv;
    mt_memcpy(peer->peer_addr, info->peer_addr, sizeof peer->peer_addr);

    if (peer->key != NULL && mt_set_lmk(peer, info->lmk, 0) != 0) {
        mt_peer_log(g_osi_funcs_p, 1, "E (%d) %s: set lmk fail\n", 0);
        g_osi_funcs_p->_free(peer->key);
        g_osi_funcs_p->_free(peer);
        return ESP_ERR_ESPNOW_FULL;
    }

    /* Append to the doubly linked list; the counts are checked as asserts. */
    head = g_mt.head;
    tail = g_mt.tail;
    if (head == NULL) {
        if (tail != NULL)
            mt_bad_peer_list(423);
        if (g_mt.peer_num != 0)
            mt_bad_peer_list(424);
        if (g_mt.encrypt_num != 0)
            mt_bad_peer_list(425);

        g_mt.tail = peer;
        g_mt.head = peer;
        peer->next = NULL;
        peer->prev = NULL;
    } else {
        if (tail == NULL)
            mt_bad_peer_list(431);

        tail->next = peer;
        peer->prev = tail;
        peer->next = NULL;
        g_mt.tail = peer;
    }

    g_mt.peer_num++;
    if (peer->key != NULL)
        g_mt.encrypt_num++;
    return ESP_OK;
}
