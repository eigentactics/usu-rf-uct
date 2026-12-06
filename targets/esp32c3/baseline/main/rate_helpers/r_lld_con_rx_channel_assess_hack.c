/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;
extern void *p_lld_env;
extern uint8_t rwip_rf[];
extern void *sdk_cfg_priv_opts;

typedef uint16_t u16_alias __attribute__((__may_alias__));
typedef uint32_t (*sample_fn)(uint32_t, uint32_t);
typedef uintptr_t (*base_fn)(uint32_t);
typedef int32_t (*rssi_fn)(uint32_t);
typedef rssi_fn rssi_slot __attribute__((__may_alias__));
typedef uint32_t (*assess_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_rx_channel_assess_hack(uint32_t connection,
                                        uint32_t failed)
{
    uint32_t sample = ((sample_fn)r_ip_funcs_p[612 / 4])(connection, failed);
    uint32_t index = ((const uint8_t *)p_lld_env)[216];
    uintptr_t base = ((base_fn)r_plf_funcs_p[188 / 4])(0x1000u);
    rssi_fn convert_rssi = *(const rssi_slot *)(rwip_rf + 32);
    uint16_t rx = *(const volatile u16_alias *)(base + 20u * index + 6u);
    int32_t rssi = convert_rssi(rx & 0xffu);

    uint8_t *env = (uint8_t *)(uintptr_t)connection;
    uint32_t channel = (rx >> 8) & 0x3fu;

    if (*(const u16_alias *)(env + 132) & 0x100u)
        env[149] = (uint8_t)rssi;

    if (failed != 0)
        return ((assess_fn)r_ip_funcs_p[552 / 4])(channel, 1, sample);

    /* The relocation addresses the symbol itself, not its stored pointer. */
    int32_t threshold =
        *(const volatile int8_t *)((uintptr_t)&sdk_cfg_priv_opts + 13u);
    if (rssi > threshold)
        return ((assess_fn)r_ip_funcs_p[552 / 4])(channel, 0, sample);

    return channel;
}
