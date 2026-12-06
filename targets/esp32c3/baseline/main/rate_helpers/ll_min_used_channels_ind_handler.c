/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t ll_min_used_channels_ind_handler(uint32_t link_id, void *param)
{
    typedef uint32_t (*count_channels_fn)(const uint8_t *);
    typedef void *(*alloc_message_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*init_operation_fn)(void *, uint32_t, uint32_t);
    typedef void (*send_message_fn)(void *);

    uint8_t *env;
    uint16_t flags;
    const uint8_t *pdu = param;

    memcpy(&env, llc_env + (link_id << 2), sizeof env);
    memcpy(&flags, env + 66, sizeof flags);

    if ((flags & 1u) == 0)
        return 36;

    if ((pdu[1] & 7u) == 0)
        return 48;

    if ((uint8_t)(pdu[2] - 2u) > 35u)
        return 48;

    uint32_t channel_count =
        ((count_channels_fn)r_modules_funcs_p[12 / 4])(env + 8);

    env[30] = (uint8_t)(pdu[1] & 7u);
    uint8_t minimum = pdu[2];
    env[31] = minimum;

    if (channel_count < minimum) {
        uint32_t task = (link_id << 8) | 1u;
        uint8_t *message =
            ((alloc_message_fn)r_modules_funcs_p[200 / 4])(269, task, task, 16);

        message[4] = 6;
        ((init_operation_fn)r_ip_funcs_p[1668 / 4])(message, link_id, 0);

        void *callback = r_ip_funcs_p[1560 / 4];
        memcpy(message, &callback, sizeof callback);

        ((send_message_fn)r_modules_funcs_p[224 / 4])(message);
    }

    return 0;
}
