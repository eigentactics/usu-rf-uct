/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_get_country_code(char *);
extern void *ieee80211_get_regdomain(const char *);
extern int esp_wifi_get_band_mode(uint32_t *);
extern int ieee80211_regdomain_chan_in_range(uint8_t);
extern uint32_t get_channel_max_bandwidth(uint8_t, void *);
extern uint32_t chm_get_band_from_chan(uint8_t);

/* Unmapped channels use bit zero, which neither support mask selects. */
static unsigned op_class_channel_bit(uint8_t channel)
{
    if (channel >= 1 && channel <= 14)
        return channel;
    if (channel >= 36 && channel <= 64 && (channel & 3u) == 0)
        return 1u + (channel - 36u) / 4u;
    if (channel >= 100 && channel <= 144 && (channel & 3u) == 0)
        return 9u + (channel - 100u) / 4u;
    if (channel >= 149 && channel <= 177 && (channel & 3u) == 1)
        return 21u + (channel - 149u) / 4u;
    return 0;
}

int esp_wifi_op_class_supported_internal(uint8_t op_class,
                                         uint8_t first_channel,
                                         uint8_t last_channel,
                                         uint8_t channel_step,
                                         uint8_t bandwidth,
                                         uint16_t *channel_flags)
{
    char country[3] = {0};
    uint32_t band_mode = 0;
    int supported = 0;

    esp_wifi_get_country_code(country);
    void *regdomain = ieee80211_get_regdomain(country);
    esp_wifi_get_band_mode(&band_mode);

    if (op_class >= 115 && op_class <= 130)
        return 0;
    if (op_class >= 81 && op_class <= 84 &&
        (band_mode & ~UINT32_C(2)) != UINT32_C(1))
        return 0;

    for (uint8_t channel = first_channel; channel <= last_channel;
         channel = (uint8_t)(channel + channel_step)) {
        if (!ieee80211_regdomain_chan_in_range(channel)) {
            if (chm_get_band_from_chan(first_channel) == 1) {
                volatile uint16_t *flags = channel_flags;
                uint16_t old_flags = *flags;
                uint16_t bit = (uint16_t)(UINT32_C(1) <<
                                          op_class_channel_bit(channel));
                *flags = (uint16_t)(old_flags | bit);
            }
            continue;
        }

        if (bandwidth == 0) {
            supported = 1;
        } else if (bandwidth <= 3 &&
                   get_channel_max_bandwidth(channel, regdomain) > 1) {
            uint32_t mask;
            if (bandwidth == 1)
                mask = UINT32_C(0x0aaaaaaa);
            else if (bandwidth == 2)
                mask = UINT32_C(0x15555554);
            else
                continue;

            if ((mask >> op_class_channel_bit(channel)) & UINT32_C(1))
                supported = 1;
        }
    }

    return supported;
}
