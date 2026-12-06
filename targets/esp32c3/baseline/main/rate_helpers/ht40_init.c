/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t ht40_state;
extern uint32_t ht40_filter;
extern uint32_t ht40_rssi_low;
extern uint32_t ht40_rssi_high;
extern uint32_t ht40_timestamp;
extern uint32_t ht40_qos;
extern uint8_t ht40_channel[15];
extern uint8_t ht40_channel_filter[15];
extern uint8_t ht40_sc_frame_cnt[64];

uint32_t ht40_init(void)
{
    ((unsigned char *)&ht40_state)[0] = 0;
    ((unsigned char *)&ht40_filter)[0] = 0;
    ((unsigned char *)&ht40_rssi_low)[0] = 0;
    ((unsigned char *)&ht40_rssi_low)[1] = 0;
    ((unsigned char *)&ht40_rssi_high)[0] = 0;
    ((unsigned char *)&ht40_rssi_high)[1] = 0;
    ht40_timestamp = 0;
    ((unsigned char *)&ht40_qos)[0] = 0;

    volatile uint8_t *channel = ht40_channel;
    volatile uint8_t *filter = ht40_channel_filter;

    for (size_t i = 0; i < sizeof ht40_channel; ++i)
        channel[i] = 0;

    for (size_t i = 0; i < sizeof ht40_channel_filter; ++i)
        filter[i] = 0;

    return (uint32_t)(uintptr_t)memset(ht40_sc_frame_cnt, 0,
                                      sizeof ht40_sc_frame_cnt);
}
