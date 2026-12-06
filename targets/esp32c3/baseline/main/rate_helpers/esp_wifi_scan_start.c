/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"

extern void *g_wifi_global_lock;
extern uint8_t ieee80211_api_old_scan_id;

extern void scan_set_scan_id(uint8_t);
extern uint8_t scan_get_scan_id(void);
extern int ieee80211_regdomain_check_channel(uint8_t);
extern int wifi_scan_start_process(void *);
extern int get_total_scan_time(const void *);
extern void wifi_log(int, int, int, const char *, ...);

/* wifi_scan_config_t, ESP-IDF v6.1.1 esp_wifi_types_generic.h */
struct wifi_scan_config {
    uint8_t *ssid;
    uint8_t *bssid;
    uint8_t channel;
    bool show_hidden;
    uint8_t reserved_10[2];
    uint32_t scan_type;
    uint32_t scan_time[3];          /* active.min, active.max, passive */
    uint8_t home_chan_dwell_time;
    uint8_t reserved_29[3];
    uint16_t ghz_2_channels;
    uint8_t reserved_34[2];
    uint32_t ghz_5_channels;
    bool coex_background_scan;
    uint8_t max_scan_ap_num;
    uint8_t reserved_42[2];
};

_Static_assert(offsetof(struct wifi_scan_config, channel) == 8, "channel");
_Static_assert(sizeof(struct wifi_scan_config) == 44, "wifi_scan_config_t size");

/*
 * A scan request with a configuration is allocated as a wifi_ioctl_req plus
 * one wifi_scan_config_t (68 bytes); the copy starts at +20 (arg3), where
 * wifi_scan_start_process reads it, leaving the last 4 bytes unused.
 * arg.u16 says whether to use the default configuration instead.
 */
#define SCAN_CONFIG_OFFSET offsetof(struct wifi_ioctl_req, arg3)
#define SCAN_REQ_SIZE (sizeof(struct wifi_ioctl_req) + sizeof(struct wifi_scan_config))

_Static_assert(SCAN_REQ_SIZE == 68, "scan request size");

#define SCAN_ID_LIMIT 128           /* scan IDs wrap at 7 bits */
#define SCAN_POLL_MS 100

int esp_wifi_scan_start(const void *config, uint8_t block)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (g_ic.init_state <= 1)
        return ESP_ERR_WIFI_NOT_STARTED;

    g_osi_funcs_p->_mutex_lock(g_wifi_global_lock);
    uint8_t scan_id = ieee80211_api_old_scan_id;
    uint8_t next_id = (uint8_t)(scan_id + 1);
    ieee80211_api_old_scan_id = next_id == SCAN_ID_LIMIT ? 0 : next_id;
    g_osi_funcs_p->_mutex_unlock(g_wifi_global_lock);
    scan_set_scan_id(scan_id);

    if (config != NULL) {
        const struct wifi_scan_config *cfg = config;
        uint8_t channel = cfg->channel;

        if (channel != 0 && !ieee80211_regdomain_check_channel(channel)) {
            const uint8_t *p = (const uint8_t *)&g_wifi_nvs->band_mode;
            uint32_t value = (uint32_t)p[0] |
                             ((uint32_t)p[1] << 8) |
                             ((uint32_t)p[2] << 16) |
                             ((uint32_t)p[3] << 24);
            wifi_log(1, 4, 1, "unsupported channel, ch_num:%d, band mode:%d",
                     (unsigned int)cfg->channel, (unsigned int)value);
            return ESP_ERR_INVALID_ARG;
        }
    }

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(
        config == NULL ? sizeof *req : SCAN_REQ_SIZE);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SCAN_START;
    req->handler = wifi_scan_start_process;
    req->arg.u16 = config == NULL;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = 0;

    if (config != NULL) {
        void *(*volatile copy_config)(void *, const void *, size_t) = memcpy;
        copy_config((uint8_t *)req + SCAN_CONFIG_OFFSET, config,
                    sizeof(struct wifi_scan_config));
    } else {
        req->arg3.u32 = 0;
    }

    int result = ieee80211_ioctl(req);
    if (result != 0 || block == 0)
        return result;

    int limit = get_total_scan_time(config);
    int waits = 0;

    for (;;) {
        uint8_t current_id = scan_get_scan_id();
        if ((int8_t)current_id < 0)
            return ESP_OK;
        if (current_id != scan_id) {
            wifi_log(1, 10, 2, "scan is cancle");
            return ESP_FAIL;
        }

        struct wifi_osi_funcs *osi = g_osi_funcs_p;
        ++waits;
        osi->_task_delay((uint32_t)osi->_task_ms_to_tick(SCAN_POLL_MS));

        if (waits >= limit) {
            wifi_log(1, 10, 5, "blocking scan timeout");
            return ESP_ERR_WIFI_TIMEOUT;
        }
    }
}
