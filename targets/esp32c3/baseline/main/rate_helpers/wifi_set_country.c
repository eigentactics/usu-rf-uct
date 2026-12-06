/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/nvs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int ieee80211_regdomain_get_country_info(const void *, void *, uint8_t *);
extern int wifi_nvs_set(uint32_t, uint32_t, uint8_t);
extern int wifi_nvs_commit(void);
extern void ieee80211_update_phy_country(void);
extern int wifi_check_home_channel(void);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

/*
 * WIFI_IOCTL_SET_COUNTRY: arg2 is the caller's struct wifi_country
 * (regdomain.h). This body reads it and the saved copy as bytes; the
 * offsets below are those of cc, schan, nchan, max_tx_power and policy.
 */
#define COUNTRY(p, f) ((p) + offsetof(struct wifi_country, f))

int wifi_set_country(void *arg)
{
    const uint8_t *country = ((const struct wifi_ioctl_req *)arg)->arg2.cptr;
    struct wifi_nvs *nvs = g_wifi_nvs;
    uint32_t info_words[3] = {0, 0, 0};
    const uint8_t *info = (const uint8_t *)info_words;
    uint8_t max_start;
    unsigned int start;
    unsigned int count;
    uint8_t *saved;
    uint8_t environment;
    uint8_t to_flash;
    uint8_t state;
    int rc;
    if (country == NULL)
        return ESP_ERR_INVALID_ARG;
    if (ieee80211_regdomain_get_country_info(country, info_words,
                                             &max_start) < 0) {
        wifi_log(1, 2, 3, "invalid country code string cc=%c%c%c\n",
                 country[0], country[1], country[2]);
        return ESP_ERR_INVALID_ARG;
    }
    start = *COUNTRY(country, schan);
    if (start < *COUNTRY(info, schan) || start > max_start) {
        wifi_log(1, 2, 3, "invalid schan: %d\n", (int)start);
        return ESP_ERR_INVALID_ARG;
    }
    count = *COUNTRY(country, nchan);
    if (count == 0 || start + count > 15) {
        wifi_log(1, 2, 3, "invalid nchan: schan=%d nchan=%d\n", (int)start, (int)count);
        return ESP_ERR_INVALID_ARG;
    }
    wifi_log(1, 2, 3, "(2.4G)set country: cc=%c%c%c schan=%d nchan=%d policy=%d",
             country[0], country[1], country[2], start, count,
             (unsigned int)load_le32(COUNTRY(country, policy)));
    saved = (uint8_t *)&nvs->country;  /* the 12-byte wifi_country record, compared and copied bytewise as retail does */
    if (load_le32(saved) == load_le32(country) &&
        *COUNTRY(saved, nchan) == *COUNTRY(country, nchan) &&
        load_le32(COUNTRY(saved, policy)) == load_le32(COUNTRY(country, policy)))
        return 0;
    /* Keep the external memcpy call even with builtin optimization enabled. */
    void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;
    void *copied = copy_bytes(saved, country, sizeof(struct wifi_country));
    environment = COUNTRY(saved, cc)[2];
    if (environment != ' ' && environment != 'I' &&
        environment != 'O' && environment != 'X')
        COUNTRY(saved, cc)[2] = ' ';
    to_flash = (uint8_t)(g_ic.storage == 0);
    *COUNTRY(saved, max_tx_power) = *COUNTRY(info, max_tx_power);
    rc = wifi_nvs_set(WIFI_NVS_ITEM_COUNTRY, (uint32_t)(uintptr_t)copied, to_flash);
    if (rc != 0)
        return rc;
    rc = wifi_nvs_commit();
    if (rc != 0)
        return rc;
    ieee80211_update_phy_country();
    state = g_ic.init_state;
    g_ic.beacon_update_pending = 1;
    if (state > 1) /* started */
        return wifi_check_home_channel() != 0 ? -1 : 0;
    return 0;
}

#undef COUNTRY
