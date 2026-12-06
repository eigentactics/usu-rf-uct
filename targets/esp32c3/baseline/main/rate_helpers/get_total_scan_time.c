/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t ieee80211_regdomain_policy(void);
extern uint8_t ieee80211_regdomain_chan_num(uint8_t);

static uint32_t load_u32(const void *src)
{
    uint32_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

static const uint8_t *load_ptr(const void *src)
{
    const uint8_t *value;
    memcpy(&value, src, sizeof value);
    return value;
}

static uint32_t scan_dwell(uint32_t value, uint32_t default_value)
{
    if (value == 0)
        return default_value;
    return value > 1500u ? 1500u : value;
}

int get_total_scan_time(const void *arg)
{
    const struct wifi_scan_config *cfg = arg;
    const uint8_t *ic = (const uint8_t *)&g_ic;
    uint8_t policy = ieee80211_regdomain_policy();
    uint8_t band = ic[offsetof(struct ieee80211com, band_mode)];
    uint32_t channels = ieee80211_regdomain_chan_num(band);

    uint32_t active_channels;
    uint32_t passive_channels;
    if (band == 1) {
        active_channels = 11;
        passive_channels = 3;
    } else if (band == 2) {
        active_channels = 12;
        passive_channels = 16;
    } else {
        active_channels = 23;
        passive_channels = 19;
    }

    uint32_t active = 120;
    uint32_t passive = 360;
    uint32_t type = 0;
    if (cfg != NULL) {
        active = scan_dwell(load_u32(&cfg->scan_time.active.max), 120);
        passive = scan_dwell(load_u32(&cfg->scan_time.passive), 360);
        type = load_u32(&cfg->scan_type);
    }

    uint32_t total;
    if (type == 1)
        total = passive * channels;
    else if (policy == 0)
        total = active_channels * active + passive_channels * passive;
    else
        total = active * channels;

    int add_home_time = load_u32(ic + offsetof(struct ieee80211com, ap_vif)) != 0;
    if (!add_home_time) {
        const uint8_t *state = load_ptr(ic + offsetof(struct ieee80211com, sta_vif));
        add_home_time = state != NULL &&
            load_u32(state + offsetof(struct net80211_vap, bss)) != 0;
    }

    if (add_home_time) {
        if (cfg != NULL) {
            type = load_u32(&cfg->scan_type);
            if (type == 0)
                add_home_time = load_ptr(ic + offsetof(struct ieee80211com, scan))
                    [offsetof(struct net80211_scan, home_chan_dwell_time)] < active;
            else if (type == 1)
                add_home_time = load_ptr(ic + offsetof(struct ieee80211com, scan))
                    [offsetof(struct net80211_scan, home_chan_dwell_time)] < passive;
            else
                add_home_time = 0;
        }

        if (add_home_time)
            total += (uint32_t)load_ptr(ic + offsetof(struct ieee80211com, scan))
                [offsetof(struct net80211_scan, home_chan_dwell_time)] * channels;
    }

    return (int)(total + 500u * channels + 200u) / 100;
}
