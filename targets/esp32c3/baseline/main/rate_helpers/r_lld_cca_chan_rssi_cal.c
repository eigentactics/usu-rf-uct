/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t p_lld_cca;

typedef uint16_t cca_halfword_t __attribute__((__may_alias__));

uint32_t r_lld_cca_chan_rssi_cal(void *arg)
{
    volatile uint8_t *out = arg;
    volatile uint8_t *state = (volatile uint8_t *)(uintptr_t)p_lld_cca;
    volatile cca_halfword_t *sum_field =
        (volatile cca_halfword_t *)(state + 10);

    uint16_t raw_sum = *sum_field;
    if (raw_sum == 0)
        return (uint32_t)(uintptr_t)arg;

    uint8_t count = state[12];
    if (count == 0)
        return (uint32_t)(uintptr_t)arg;

    int32_t sum = (int32_t)raw_sum;
    if (raw_sum >= 0x8000u)
        sum -= 0x10000;

    uint8_t raw_rssi = (uint8_t)(sum / (int32_t)count);
    int32_t rssi = (int32_t)raw_rssi - (raw_rssi >= 0x80u ? 256 : 0);

    out[1] = raw_rssi;
    *sum_field = 0;
    state[12] = 0;

    uint8_t raw_threshold = state[7];
    int32_t threshold =
        (int32_t)raw_threshold - (raw_threshold >= 0x80u ? 256 : 0);
    uint8_t flags = out[0];

    if (threshold < rssi) {
        flags |= 0x02u;
    } else {
        flags = (uint8_t)((flags & 0xFDu) | 0x09u);
        out[8] = 0;
    }
    out[0] = flags;

    return (uint32_t)(uintptr_t)arg;
}
