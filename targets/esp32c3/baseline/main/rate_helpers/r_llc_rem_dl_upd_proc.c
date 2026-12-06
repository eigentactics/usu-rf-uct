/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void *bt_rf_coex_cfg_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t llc_ll_length_rsp_pdu_send(uint32_t, uint32_t, uint32_t,
                                          uint32_t, uint32_t);

typedef uint32_t (*coex_query_fn)(void);
typedef const uint8_t *(*platform_config_fn)(void);
typedef void (*length_update_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t);
typedef void (*length_notify_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);

static uint16_t load_u16(const void *src)
{
    uint16_t value;
    memcpy(&value, src, sizeof value);
    return value;
}

static void store_u16(void *dst, uint16_t value)
{
    memcpy(dst, &value, sizeof value);
}

static uint8_t *load_ptr(const void *src)
{
    uint8_t *value;
    memcpy(&value, src, sizeof value);
    return value;
}

static uint32_t min_u32(uint32_t a, uint32_t b)
{
    return a < b ? a : b;
}

static uint32_t max_u32(uint32_t a, uint32_t b)
{
    return a > b ? a : b;
}

static uint32_t adjust_coded_time(uint32_t time, uint32_t cfg_offset)
{
    const uint32_t coded_min = 0x0a90;

    time = max_u32(time, coded_min);
    if (((coex_query_fn)r_modules_funcs_p[392 / 4])() != 0) {
        uint32_t limit = coded_min;
        if (((coex_query_fn)r_modules_funcs_p[392 / 4])() != 0) {
            const uint8_t *cfg =
                load_ptr((const uint8_t *)bt_rf_coex_cfg_p + 68);
            limit = max_u32(load_u16(cfg + cfg_offset), coded_min);
        }
        time = min_u32(time, limit);
    }
    return time;
}

uint32_t r_llc_rem_dl_upd_proc(void *link_arg, uint32_t peer_tx_time,
                              uint32_t peer_tx_octets, uint32_t peer_rx_time,
                              uint32_t peer_rx_octets)
{
    const uint32_t link = (uint32_t)(uintptr_t)link_arg;
    const uint8_t *slot = llc_env + (link << 2);
    uint8_t *env = load_ptr(slot);

    uint32_t tx_octets = min_u32(peer_rx_octets, load_u16(env + 32));
    uint32_t tx_time = min_u32(peer_rx_time, load_u16(env + 34));
    uint32_t rx_octets = min_u32(peer_tx_octets, 251);
    uint32_t rx_time = min_u32(peer_tx_time, 0x4290);

    if (env[28] == 3) {
        tx_time = adjust_coded_time(tx_time, 2);
        if (env[29] == 3)
            rx_time = adjust_coded_time(rx_time, 0);
    } else if (env[29] == 3) {
        rx_time = adjust_coded_time(rx_time, 0);
    } else {
        int allow_long_times = 0;

        if ((load_u16(env + 66) & 0x80) != 0) {
            const uint8_t *cfg =
                ((platform_config_fn)r_plf_funcs_p[56 / 4])();
            if (link < cfg[13]) {
                const uint8_t *current_env = load_ptr(slot);
                allow_long_times =
                    current_env != 0 && (current_env[49] & 0x08) != 0;
            }
        }

        if (!allow_long_times) {
            tx_time = min_u32(tx_time, 0x0848);
            rx_time = min_u32(rx_time, 0x0848);
        }
    }

    if (load_u16(env + 22) != rx_octets ||
        load_u16(env + 20) != tx_octets ||
        load_u16(env + 26) != rx_time ||
        load_u16(env + 24) != tx_time) {
        length_update_fn update = (length_update_fn)r_ip_funcs_p[812 / 4];

        store_u16(env + 22, (uint16_t)rx_octets);
        store_u16(env + 20, (uint16_t)tx_octets);
        store_u16(env + 26, (uint16_t)rx_time);
        store_u16(env + 24, (uint16_t)tx_time);

        update(link, tx_time, tx_octets, rx_time, rx_octets);
        ((length_notify_fn)r_ip_funcs_p[1488 / 4])(
            link, 0, tx_time, tx_octets, rx_time, rx_octets);
    }

    return llc_ll_length_rsp_pdu_send(link, tx_time, tx_octets,
                                      rx_time, rx_octets);
}
