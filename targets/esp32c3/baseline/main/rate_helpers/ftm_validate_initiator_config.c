/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ftm.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern int ieee80211_sta_is_connected(void);
extern int ieee80211_regdomain_chan_in_range(uint8_t);

/* esp_wifi_ftm_initiate_session() argument checks. */
int ftm_validate_initiator_config(const struct ftm_initiator_cfg *config)
{
    const uint8_t zero_peer[6] = {0};
    unsigned frame_count = config->frm_count;

    switch (frame_count) {
    case 0:
    case 8:
    case 16:
    case 24:
    case 32:
    case 64:
        break;
    default:
        wifi_log(1, 2, 1, "Invalid value(%d) for Frm Count, Valid options - 0/8/16/24/32/64", frame_count);
        return ESP_ERR_INVALID_ARG;
    }

    /* burst_period is read as two bytes (the retail code does not assume alignment). */
    const uint8_t *period = (const uint8_t *)&config->burst_period;
    unsigned burst_period = (unsigned)period[0] | ((unsigned)period[1] << 8);
    if (burst_period == 1 || burst_period > 255) {
        wifi_log(1, 2, 1, "Invalid Burst Period - %d! Valid range is 2-255 (0 - NP)", burst_period);
        return ESP_ERR_INVALID_ARG;
    }

    if (ieee80211_sta_is_connected() == 0) {
        /* Preserve the external memcmp call rather than inlining it. */
        int (*volatile compare)(const void *, const void *, size_t) = memcmp;
        if (compare(config->resp_mac, zero_peer, sizeof zero_peer) == 0) {
            wifi_log(1, 2, 1, "Responder MAC address cannot be NULL in connectionless mode!");
            return ESP_ERR_NOT_SUPPORTED;
        }
    }

    if (ieee80211_regdomain_chan_in_range(config->channel) != 0)
        return ESP_OK;

    wifi_log(1, 2, 1, "channel=%d is invalid\n", (unsigned)config->channel);
    return ESP_ERR_INVALID_ARG;
}
