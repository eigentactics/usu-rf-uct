/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void (*event_clear_fn)(uint32_t);
typedef void (*header_extract_fn)(uint8_t *, uint8_t *);
typedef void (*command_dispatch_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*command_limit_fn)(uint32_t);
typedef uint32_t (*payload_alloc_fn)(uint32_t, uint32_t);
typedef uint32_t (*env_handler_fn)(uint8_t *);
typedef uint32_t (*payload_read_fn)(uint8_t *, uint32_t);

uint32_t r_h4tl_cmd_hdr_rx_evt_handler(void)
{
    uint8_t *const env = h4tl_env;

    ((event_clear_fn)r_modules_funcs_p[59])(9);
    ((header_extract_fn)r_modules_funcs_p[32])(env, env + 10);

    const uint32_t length = env[12];
    const uint32_t opcode = (uint32_t)env[10] | ((uint32_t)env[11] << 8);

    if (length == 0) {
        ((command_dispatch_fn)r_ip_funcs_p[11])(opcode, 0, 0);
        return ((env_handler_fn)r_modules_funcs_p[30])(env);
    }

    if (((command_limit_fn)r_ip_funcs_p[10])(opcode) < length)
        return ((env_handler_fn)r_modules_funcs_p[25])(env);

    const uint32_t alloc_length = env[12];
    env[8] = 0;
    env[9] = 0;

    const uint32_t payload = ((payload_alloc_fn)r_modules_funcs_p[72])(
        alloc_length, 2);
    env[4] = (uint8_t)payload;
    env[5] = (uint8_t)(payload >> 8);
    env[6] = (uint8_t)(payload >> 16);
    env[7] = (uint8_t)(payload >> 24);

    if (payload == 0)
        return ((env_handler_fn)r_modules_funcs_p[25])(env);

    return ((payload_read_fn)r_modules_funcs_p[29])(env, env[12]);
}
