/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*prn_step_fn)(uint32_t);
typedef uint32_t (*prn_mix_fn)(uint32_t, uint32_t);

uint32_t r_lld_cca_chan_prn_s(uint32_t value, uint32_t channel_id)
{
    value ^= channel_id;

    for (unsigned round = 0; round < 3; ++round) {
        /* RV32 table offsets: 0x960 and 0x964. */
        prn_step_fn step = (prn_step_fn)r_ip_funcs_p[600];
        value = step(value);

        /* Reload the table after the external call. */
        prn_mix_fn mix = (prn_mix_fn)r_ip_funcs_p[601];
        value = mix(value, channel_id);
    }

    return value;
}
