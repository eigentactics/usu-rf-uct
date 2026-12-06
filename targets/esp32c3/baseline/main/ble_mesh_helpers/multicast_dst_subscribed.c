/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *bt_mesh_ext_elem_find(uint16_t addr);
extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern uint16_t bt_mesh_ext_sub_get_net_idx(void *subnet);
extern bool bt_mesh_directed_proxy_server_match(void *subnet, uint16_t dst);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static int (*load_fn1(const uint8_t *p))(void *)
{
    int (*fn)(void *);
    memcpy(&fn, p, sizeof(fn));
    return fn;
}

static bool (*load_fn2(const uint8_t *p))(uint16_t, uint16_t)
{
    bool (*fn)(uint16_t, uint16_t);
    memcpy(&fn, p, sizeof(fn));
    return fn;
}

bool multicast_dst_subscribed(void *subnet, uint16_t dst)
{
    if (bt_mesh_ext_elem_find(dst) != NULL) {
        return true;
    }

    if ((load_u32(bt_mesh_ext_config_get()) & (1U << 14)) != 0U) {
        int (*fn392)(void *) = load_fn1(bt_mesh_ext_funcs_get() + 392);
        if (fn392(subnet) == 1) {
            bool (*fn256)(uint16_t, uint16_t) = load_fn2(bt_mesh_ext_funcs_get() + 256);
            uint16_t net_idx = bt_mesh_ext_sub_get_net_idx(subnet);
            if (fn256(net_idx, dst)) {
                return true;
            }
        }
    }

    if ((load_u32(bt_mesh_ext_config_get()) & (1U << 7)) == 0U) {
        return false;
    }

    {
        int (*fn376)(void *) = load_fn1(bt_mesh_ext_funcs_get() + 376);
        if (fn376(subnet) != 1) {
            return false;
        }
    }

    return bt_mesh_directed_proxy_server_match(subnet, dst);
}
