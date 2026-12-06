/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern unsigned char *lld_con_env[];
extern const uint16_t fixed_tx_time[];
extern unsigned char sdk_cfg_priv_opts[];

extern void r_lld_con_evt_time_update(uint32_t link_id);
extern const unsigned char *r_sdk_config_get_opts(void);
extern void r_sch_slice_per_add(uint32_t type, uint32_t id,
                               uint32_t interval, uint32_t duration,
                               uint32_t flags);
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t duration,
                                     uint32_t link_id);

static uint16_t load_u16(const unsigned char *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const unsigned char *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(unsigned char *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

uint32_t r_lld_con_evt_time_update_eco(uint32_t link_id)
{
    unsigned char *env = lld_con_env[link_id];

    r_lld_con_evt_time_update(link_id);
    const unsigned char *opts = r_sdk_config_get_opts();

    if (opts[21] == 0) {
        uint32_t phy = env[147];
        if (phy == 3)
            phy = 2;

        uint32_t time_138 = load_u16(env + 138);
        uint32_t time_136 = load_u16(env + 136);
        uint32_t duration = time_136 > time_138 ? time_136 : time_138;

        duration = 2u * (duration + 150u + fixed_tx_time[phy])
                 + load_u16(sdk_cfg_priv_opts + 50);
        if (duration < 2500u)
            duration = 2500u;

        uint32_t interval = load_u32(env + 100);
        uint32_t id = env[142];
        store_u32(env + 92, duration);
        store_u32(env + 16, duration);
        r_sch_slice_per_add(4u, id, interval, (uint16_t)duration, 0u);
    }

    return r_ble_log_internal_x2(0x400300fau, load_u32(env + 92), link_id);
}
