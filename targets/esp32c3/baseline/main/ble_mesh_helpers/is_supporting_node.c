/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

extern const uint8_t *bt_mesh_ext_config_get(void);
extern const uint8_t *bt_mesh_ext_funcs_get(void);
extern void bt_mesh_lib_log_debug(const char *fmt, ...);

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof(v));
    return v;
}

static int (*load_fn(const uint8_t *p))(void *)
{
    int (*fn)(void *);
    memcpy(&fn, p, sizeof(fn));
    return fn;
}

bool is_supporting_node(void *subnet)
{
    if ((load_u32(bt_mesh_ext_config_get()) & (1U << 14)) != 0U) {
        int (*fn392)(void *) = load_fn(bt_mesh_ext_funcs_get() + 392);
        if (fn392(subnet) == 1) {
            bt_mesh_lib_log_debug("IsSupFrnd");
            return true;
        }
    }

    if ((load_u32(bt_mesh_ext_config_get()) & (1U << 7)) == 0U) {
        return false;
    }

    {
        int (*fn376)(void *) = load_fn(bt_mesh_ext_funcs_get() + 376);
        if (fn376(subnet) != 1) {
            return false;
        }
    }

    bt_mesh_lib_log_debug("IsSupPxy");
    return true;
}
