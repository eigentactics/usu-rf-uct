/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"
#include "net80211/chm.h"

extern int ieee80211_send_action_vendor_spec(
    uint8_t ifidx, const uint8_t *dest, const uint8_t *data, uint16_t len,
    unsigned has_send_cb, uint32_t peer_arg);

extern int mt_memcmp(const void *, const void *, size_t) __asm__("memcmp");

static void mt_log_error(const char *format)
{
    static const char tag[] = ESPNOW_TAG;
    struct wifi_osi_funcs *osi = g_osi_funcs_p;

    if (osi != NULL) {
        void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;

        if (log != NULL) {
            uint32_t (*timestamp)(void) = osi->_log_timestamp;
            unsigned ticks = timestamp();
            log(1, tag, format, ticks, tag);
        }
    }
}

int mt_send(const uint8_t *dest, const uint8_t *data, uint32_t len)
{
    if (dest == NULL || data == NULL || len == 0 || len > ESP_NOW_MAX_DATA_LEN_V2) {
        mt_log_error("E (%d) %s: Invalid argument!\n");
        return ESP_ERR_ESPNOW_ARG;
    }

    struct mt_peer *peer = g_mt.head;
    while (peer != NULL) {
        if (mt_memcmp(peer->peer_addr, dest, ESP_NOW_ETH_ALEN) == 0)
            break;
        peer = peer->next;
    }
    if (peer == NULL)
        return ESP_ERR_ESPNOW_NOT_FOUND;

    /* Channel 0 means "the current home channel". */
    uint8_t channel = peer->channel;
    if (channel != 0) {
        if (g_chm->home_chan[0] != channel) {
            mt_log_error("E (%d) %s: Peer channel is not equal to the home channel, send fail!\n");
            return ESP_ERR_ESPNOW_CHAN;
        }
    }

    unsigned has_send_cb = g_mt.send_cb != NULL;
    uint32_t peer_arg = (uint32_t)(uintptr_t)peer->rate_config;
    int result = ieee80211_send_action_vendor_spec(
        peer->ifidx, dest, data, (uint16_t)len, has_send_cb, peer_arg);

    switch (result) {
    case ESP_ERR_NO_MEM:
        return ESP_ERR_ESPNOW_NO_MEM;
    case -1:
        return ESP_ERR_ESPNOW_INTERNAL;
    case ESP_ERR_WIFI_BASE + 4:          /* ESP_ERR_WIFI_IF */
        return ESP_ERR_ESPNOW_IF;
    default:
        return result;
    }
}
