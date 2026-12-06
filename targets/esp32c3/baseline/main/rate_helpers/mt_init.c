/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"

typedef void (*mt_callback_t)(void);

extern void mt_send_cb(void);
extern void mt_recv_cb(void);
extern void mt_get_lmk(void);

extern int pp_register_tx_cb(mt_callback_t, unsigned, unsigned);
extern void register_ieee80211_action_vendor_spec_cb(mt_callback_t);
extern void register_ieee80211_action_vendor_get_key_cb(mt_callback_t);
extern void esp_wifi_internal_configure_wake_window(unsigned, uint16_t *);

/* Keep the explicit call to the external memset symbol. */
extern void *mt_memset(void *, int, size_t) __asm__("memset");

int mt_init(void)
{
    static const char tag[] = ESPNOW_TAG;
    static const char error_fmt[] =
        "E (%d) %s: Register send call back fail!\n";
    static const char info_fmt[] =
        "I (%d) %s: espnow [version: %d.0] init\n";

    mt_memset(&g_mt, 0, sizeof g_mt);
    /* Default PMK: byte i is i*i. */
    for (unsigned i = 0; i < sizeof g_mt.pmk; ++i)
        g_mt.pmk[i] = (uint8_t)(i * i);

    int failed = pp_register_tx_cb(mt_send_cb, 7, 0) != 0;
    if (!failed) {
        register_ieee80211_action_vendor_spec_cb(mt_recv_cb);
        register_ieee80211_action_vendor_get_key_cb(mt_get_lmk);

        *(volatile uint16_t *)&g_mt.wake_window = UINT16_MAX;
        esp_wifi_internal_configure_wake_window(1, &g_mt.wake_window);
    }

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    if (osi != NULL) {
        void (*log)(unsigned int, const char *, const char *, ...) = osi->_log_write;
        if (log != NULL) {
            uint32_t (*timestamp)(void) = osi->_log_timestamp;
            unsigned now = timestamp();

            if (failed)
                log(1, tag, error_fmt, now, tag);
            else
                log(3, tag, info_fmt, now, tag, (int)g_mt_version);
        }
    }

    return failed ? ESP_ERR_ESPNOW_INTERNAL : ESP_OK;
}
