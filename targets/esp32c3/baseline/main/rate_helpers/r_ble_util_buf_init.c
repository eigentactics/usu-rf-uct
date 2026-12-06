/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef const uint8_t *(*plf_config_fn)(void *);
typedef uint32_t (*module_list_init_fn)(void *, void *, uint32_t, uint32_t);
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

static inline void store16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

uint32_t r_ble_util_buf_init(void *arg)
{
    uint8_t *env;

    if (arg != NULL) {
        uint32_t mode = (uint8_t)((uintptr_t)arg - 1u);
        if (mode > 1u)
            return mode;

        module_list_init_fn init = (module_list_init_fn)r_modules_funcs_p[15];
        env = p_ble_util_buf_env;
        init(env, env + 32, 8, 20);

        env = p_ble_util_buf_env;
        init = (module_list_init_fn)r_modules_funcs_p[15];
        init(env + 8, env + 192, 8, env[442]);

        init = (module_list_init_fn)r_modules_funcs_p[15];
        env = p_ble_util_buf_env;
        init(env + 16, env + 264, 8, 12);

        init = (module_list_init_fn)r_modules_funcs_p[15];
        env = p_ble_util_buf_env;
        return init(env + 24, env + 360, 8, 10);
    }

    /* Keep the external call and forward its actual return value. */
    void *(*volatile clear)(void *, int, size_t) = memset;
    void *cleared = clear(p_ble_util_buf_env, 0, 444);

    env = p_ble_util_buf_env;
    env[442] = 9;
    store16(env + 440, 272);

    plf_config_fn get_config = (plf_config_fn)r_plf_funcs_p[14];
    const uint8_t *config = get_config(cleared);

    env = p_ble_util_buf_env;
    env[443] = config[16];

    for (unsigned i = 0; i < 20; ++i)
        store16(env + 188 - 8 * i, (uint16_t)(0x1e01u - 27u * i));

    for (int i = (int)env[442] - 1; i >= 0; --i)
        store16(env + 196 + 8 * i, (uint16_t)(0x7805u + 1024u * (unsigned)i));

    for (unsigned i = 0; i < 12; ++i)
        store16(env + 356 - 8 * i, (uint16_t)(0xc800u - 1024u * i));

    store16(env + 436, 0x6c00);
    store16(env + 420, 0x5c00);
    store16(env + 428, 0x6400);
    store16(env + 404, 0x4c00);
    store16(env + 412, 0x5400);
    store16(env + 388, 0x3c00);
    store16(env + 396, 0x4400);
    store16(env + 372, 0x2c00);
    store16(env + 380, 0x3400);
    store16(env + 364, 0x2400);

    return UINT32_MAX;
}
