/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "net80211/config.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"

/* g_wifi_nvs->sta_ssid: 4-byte length word, then the SSID. */
#define STA_SSID offsetof(struct wifi_nvs, sta_ssid)
extern uint8_t *sta_get_owe_data(void);
extern int wifi_nvs_set(uint32_t, void *, uint32_t);
extern int wifi_nvs_commit(void);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

/*
 * Forget the saved OWE transition data (sta.owe_data) when it belongs to the
 * configured STA SSID.
 */
int owe_trans_data_del(void)
{
    struct wifi_owe_transition_data *owe =
        (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();
    const uint8_t *nvs = (const uint8_t *)g_wifi_nvs;
    uint32_t owe_len = load_le32((const uint8_t *)&owe->open_ssid_len);
    uint32_t nvs_len = load_le32(nvs + STA_SSID);

    if (nvs_len != owe_len)
        return 0;
    if (memcmp(nvs + STA_SSID + 4, owe->open_ssid, nvs_len) != 0)
        return 0;

    memset(owe, 0, sizeof g_wifi_nvs->sta_owe_data);
    int result = wifi_nvs_set(WIFI_NVS_ITEM_STA_OWE_DATA, owe,
                              g_ic.storage == 0);
    if (result != 0)
        return result;

    return wifi_nvs_commit();
}
