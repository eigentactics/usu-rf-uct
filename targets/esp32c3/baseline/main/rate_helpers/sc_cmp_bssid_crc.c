/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *pAPListHead;
extern uint32_t g_change_ap;
extern void *g_config_data;
extern uint8_t lock_type[8];
extern void **g_osi_funcs_p;
extern void *SC_TAG;

extern uint8_t esp_crc8(const uint8_t *data, uint32_t len);
extern int chm_get_band_from_chan(uint8_t channel);
extern int esp_wifi_set_channel(uint8_t primary, int secondary);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(int, const char *, const char *, ...);

enum {
    AP_TYPE = 49,
    AP_CHANNEL = 84,
    AP_NEXT = 88,
    CONFIG_CHANNEL = 2614,
    CONFIG_TYPE = 2797,
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4
};

static uint32_t load_word(const void *p)
{
    return *(const alias_u32 *)p;
}

static const uint8_t *ap_next(const void *ap)
{
    return (const uint8_t *)(uintptr_t)
        load_word((const uint8_t *)ap + AP_NEXT);
}

uint32_t sc_cmp_bssid_crc(uint32_t crc)
{
    const uint8_t *ap = ap_next(pAPListHead);

    if (*(const uint8_t *)&g_change_ap != 0) {
        uint8_t band2_matches = 0;
        uint8_t other_matches = 0;
        int wanted_band;

        for (; ap != 0; ap = ap_next(ap)) {
            if (esp_crc8(ap, 6) == crc) {
                if (chm_get_band_from_chan(ap[AP_CHANNEL]) == 2)
                    ++band2_matches;
                else
                    ++other_matches;
            }
        }

        if (chm_get_band_from_chan(
                ((const uint8_t *)g_config_data)[CONFIG_CHANNEL]) == 1 &&
            band2_matches == 1) {
            wanted_band = 2;
        } else if (chm_get_band_from_chan(
                       ((const uint8_t *)g_config_data)[CONFIG_CHANNEL]) == 2 &&
                   other_matches == 1) {
            wanted_band = 1;
        } else {
            return 0;
        }

        for (ap = ap_next(pAPListHead); ap != 0; ap = ap_next(ap)) {
            if (esp_crc8(ap, 6) == crc &&
                chm_get_band_from_chan(ap[AP_CHANNEL]) == wanted_band)
                return (uint32_t)(uintptr_t)ap;
        }
        return 0;
    }

    uint8_t matches = 0;
    for (; ap != 0; ap = ap_next(ap)) {
        if (esp_crc8(ap, 6) == crc)
            ++matches;
    }
    if (matches != 1)
        return 0;

    for (ap = ap_next(pAPListHead); ap != 0; ap = ap_next(ap)) {
        uint32_t lock = load_word(lock_type + 4);
        uint8_t *config = g_config_data;

        if (lock == 0) {
            if (ap[AP_CHANNEL] == config[CONFIG_CHANNEL] &&
                ap[AP_TYPE] == config[CONFIG_TYPE] &&
                esp_crc8(ap, 6) == crc)
                return (uint32_t)(uintptr_t)ap;
            continue;
        }

        uint8_t ap_type = ap[AP_TYPE];
        uint8_t config_type = config[CONFIG_TYPE];
        if (ap_type != config_type && !(ap_type == 4 && config_type == 3))
            continue;
        if (esp_crc8(ap, 6) != crc)
            continue;

        config = g_config_data;
        uint8_t channel = ap[AP_CHANNEL];
        if (config[CONFIG_CHANNEL] != channel) {
            config[CONFIG_CHANNEL] = channel;

            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                log_write_fn log_write = (log_write_fn)osi[OSI_LOG_WRITE];
                if (log_write != 0) {
                    const char *tag = (const char *)SC_TAG;
                    log_timestamp_fn timestamp =
                        (log_timestamp_fn)osi[OSI_LOG_TIMESTAMP];
                    uint32_t now = timestamp();
                    const char *message_tag = (const char *)SC_TAG;
                    int current_channel =
                        ((const uint8_t *)g_config_data)[CONFIG_CHANNEL];

                    log_write(3, tag, "I (%d) %s: fix channel to %d\n",
                              (int)now, message_tag, current_channel);
                }
            }

            esp_wifi_set_channel(
                ((const uint8_t *)g_config_data)[CONFIG_CHANNEL], 0);
        }
        return (uint32_t)(uintptr_t)ap;
    }

    return 0;
}
