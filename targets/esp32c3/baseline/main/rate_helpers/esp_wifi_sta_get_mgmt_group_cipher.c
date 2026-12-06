/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"
#include "net80211/config.h"

/*
 * Map the internal management group cipher to wifi_cipher_type_t:
 * 9 -> WIFI_CIPHER_TYPE_AES_CMAC128, 13 -> AES_GMAC128, 14 -> AES_GMAC256,
 * anything else -> WIFI_CIPHER_TYPE_NONE.
 */
uint8_t esp_wifi_sta_get_mgmt_group_cipher(void)
{
    static const uint8_t cipher_map[6] = {
        WIFI_CIPHER_TYPE_AES_CMAC128, 0, 0, 0,
        WIFI_CIPHER_TYPE_AES_GMAC128, WIFI_CIPHER_TYPE_AES_GMAC256,
    };
    const uint8_t index = (uint8_t)(
        g_ic.sta_security.mgmt_group_cipher - NET80211_CIPHER_AES_CMAC_128);
    return index < sizeof cipher_map ? cipher_map[index]
                                     : WIFI_CIPHER_TYPE_NONE;
}
