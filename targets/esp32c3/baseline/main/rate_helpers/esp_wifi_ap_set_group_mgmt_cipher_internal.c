/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

extern uint32_t cipher_type_map_public_to_internal(uint32_t);

void esp_wifi_ap_set_group_mgmt_cipher_internal(uint32_t cipher)
{
    g_ic.ap_group_mgmt_cipher = (uint16_t)cipher_type_map_public_to_internal(cipher);
}
