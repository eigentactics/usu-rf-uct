/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_cca_chan_sel_2(uint32_t arg0, uint32_t arg1,
                            uint32_t channel_map, uint32_t channel_count)
{
    typedef uint32_t (*prn_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*remap_fn)(uint32_t, uint32_t);

    prn_fn generate_prn = (prn_fn)r_ip_funcs_p[603];
    uint32_t prn = generate_prn(arg0, arg1, channel_map, channel_count);
    uint32_t channel = prn % 37u;
    const uint8_t *map = (const uint8_t *)(uintptr_t)channel_map;

    if ((map[channel >> 3] >> (channel & 7u)) & 1u)
        return channel;

    uint32_t product = channel_count * prn;
    uint32_t index = (uint8_t)(product >> 16);

    remap_fn remap = (remap_fn)r_ip_funcs_p[598];
    return remap(channel_map, index);
}
