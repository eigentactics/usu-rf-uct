/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern void mt_copy_peer(struct esp_now_peer_info *out, const struct mt_peer *peer);

/* Walks the unicast peers with g_mt.fetch_cursor; restart rewinds it to the head. */
int mt_fetch_peer(uint32_t restart, struct esp_now_peer_info *out)
{
    if (out == 0) {
        static const char tag[] = ESPNOW_TAG;
        static const char format[] = "E (%d) %s: Peer is NULL\n";
        struct wifi_osi_funcs *osi = g_osi_funcs_p;

        if (osi != 0) {
            void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
            if (log != 0) {
                uint32_t (*timestamp)(void) = osi->_log_timestamp;
                unsigned now = timestamp();
                log(1, tag, format, (int)now, tag);
            }
        }
        return ESP_ERR_ESPNOW_ARG;
    }

    volatile struct mt_state *const mt = &g_mt;
    if (restart != 0)
        mt->fetch_cursor = mt->head;

    /* Skip group-address peers. */
    const volatile struct mt_peer *peer = mt->fetch_cursor;
    int skipped = 0;
    while (peer != 0 && (peer->peer_addr[0] & 1u) != 0) {
        peer = peer->next;
        skipped = 1;
    }

    if (skipped)
        mt->fetch_cursor = (struct mt_peer *)peer;
    if (peer == 0)
        return ESP_ERR_ESPNOW_NOT_FOUND;

    mt_copy_peer(out, (const struct mt_peer *)peer);

    /* Advance from the cursor as it stands after the copy. */
    peer = mt->fetch_cursor;
    mt->fetch_cursor = peer->next;
    return ESP_OK;
}
