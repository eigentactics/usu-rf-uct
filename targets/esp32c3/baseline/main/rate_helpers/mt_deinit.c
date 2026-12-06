/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

extern int esp_wifi_internal_offchan_cancel(unsigned int type);
extern void unregister_ieee80211_action_vendor_spec_cb(void);
extern void pp_unregister_tx_cb(unsigned int type);
extern void unregister_ieee80211_action_vendor_get_key_cb(void);
extern int esp_wifi_internal_configure_wake_window(unsigned int window,
                                                   void *state);
extern void mt_clear_lmk(struct mt_peer *peer);
extern int ieee80211_mt_key_is_mask_zero(unsigned int index);

/* The retail body reloads every g_mt and peer field it touches. */
typedef volatile struct mt_state mt_state_v;
typedef volatile struct mt_peer mt_peer_v;

static const char mt_tag[] = ESPNOW_TAG;

static _Noreturn void mt_deinit_invariant_failed(int line)
{
    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (osi != 0) {
        void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
        if (log != 0) {
            unsigned int timestamp = osi->_log_timestamp();
            log(1, mt_tag, "E (%d) %s: %s %d\n", timestamp, mt_tag,
                "manatick.c", line);
        }
    }

    /* The disassembly does not include the invariant-failure targets. */
    __builtin_trap();
}

int mt_deinit(void)
{
    mt_state_v *const mt = &g_mt;

    esp_wifi_internal_offchan_cancel(1);
    mt->recv_cb = NULL;
    mt->send_cb = NULL;
    unregister_ieee80211_action_vendor_spec_cb();
    pp_unregister_tx_cb(7);
    unregister_ieee80211_action_vendor_get_key_cb();
    esp_wifi_internal_configure_wake_window(0, &g_mt.wake_window);

    /* Pop and free every peer from the head. */
    mt_peer_v *peer = mt->head;
    while (peer != 0) {
        mt->head = peer->next;

        if (peer->key != 0) {
            mt->encrypt_num = mt->encrypt_num - 1;
            mt_clear_lmk((struct mt_peer *)peer);
            g_osi_funcs_p->_free(peer->key);
        }

        struct esp_now_rate_config *rate_config = peer->rate_config;
        if (rate_config != 0)
            g_osi_funcs_p->_free(rate_config);

        g_osi_funcs_p->_free((void *)peer);
        int32_t count = mt->peer_num;
        peer = mt->head;
        mt->peer_num = count - 1;
    }

    if (mt->peer_num != 0)
        mt_deinit_invariant_failed(263);
    if (mt->encrypt_num != 0)
        mt_deinit_invariant_failed(264);

    mt->fetch_cursor = 0;
    mt->tail = 0;

    if (!ieee80211_mt_key_is_mask_zero(0))
        mt_deinit_invariant_failed(268);
    if (!ieee80211_mt_key_is_mask_zero(1))
        mt_deinit_invariant_failed(269);

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (osi != 0) {
        void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
        if (log != 0) {
            unsigned int timestamp = osi->_log_timestamp();
            log(3, mt_tag, "I (%d) %s: espnow [version: %d.0] deinit\n",
                timestamp, mt_tag, (int)g_mt_version);
        }
    }

    return 0;
}
