/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"

extern uint8_t *sta_get_owe_data(void);
extern uint32_t chm_get_channel_index(uint8_t);

int scan_owe_pref_chan(void)
{
    struct wifi_owe_transition_data *owe =
        (struct wifi_owe_transition_data *)(void *)sta_get_owe_data();
    if (owe == 0)
        return 0;

    uint8_t first_chan = owe->open_channel;
    uint8_t second_chan = owe->owe_channel;
    uint32_t first_index = chm_get_channel_index(first_chan);
    uint32_t second_index = chm_get_channel_index(second_chan);

    if (first_chan == 0 || first_index == 255u ||
        second_chan == 0 || second_index == 255u)
        return 0;

    switch (g_ic.band_mode) {
    case 1:
        return first_index < 14u && second_index < 14u;
    case 2:
        return first_index >= 14u && second_index >= 14u;
    default:
        return 1;
    }
}
