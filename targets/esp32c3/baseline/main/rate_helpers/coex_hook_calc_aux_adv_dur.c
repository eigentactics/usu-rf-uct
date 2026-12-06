/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

typedef uint32_t (*packet_duration_fn)(uint32_t, uint32_t);

uint32_t coex_hook_calc_aux_adv_dur(uint32_t length, uint32_t rate)
{
    uint32_t full_packets = (uint32_t)(uint8_t)(length / 240u + 1u) - 1u;
    uint16_t remainder = (uint16_t)(length - 240u * full_packets);

    packet_duration_fn packet_duration =
        (packet_duration_fn)r_modules_funcs_p[1];
    uint32_t full_duration = (packet_duration(255u, rate) + 300u) * full_packets;

    packet_duration = (packet_duration_fn)r_modules_funcs_p[1];
    uint32_t tail_duration = packet_duration((uint8_t)(remainder + 1u), rate);

    return full_duration + tail_duration + 300u;
}
