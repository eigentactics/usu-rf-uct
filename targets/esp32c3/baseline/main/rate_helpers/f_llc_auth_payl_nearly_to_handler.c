/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *alias_ptr __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef const uint8_t *(*get_config_fn)(void *, uint32_t, uint32_t);
typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_msg_fn)(void *, uint32_t, uint32_t);
typedef void (*send_msg_fn)(void *);

uint32_t f_llc_auth_payl_nearly_to_handler(void *arg0, uint32_t arg1,
                                         uint32_t task_id)
{
    uint32_t link_id = task_id >> 8;
    const volatile alias_ptr *slot =
        (const volatile alias_ptr *)(llc_env + 4u * link_id);
    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
    const uint8_t *saved_env = *slot;
    const uint8_t *config = get_config(arg0, arg1, task_id);

    if (link_id >= config[13])
        return 0;

    const uint8_t *current_env = *slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u)
        return 0;

    if ((*(const alias_u16 *)(saved_env + 66) & 0x20u) == 0)
        return 0;

    uint8_t *msg =
        ((alloc_msg_fn)r_modules_funcs_p[50])(268u, task_id, task_id, 8u);
    msg[4] = 8u;
    ((init_msg_fn)r_ip_funcs_p[417])(msg, link_id, 0u);
    *(alias_ptr *)msg = r_ip_funcs_p[387];
    ((send_msg_fn)r_modules_funcs_p[56])(msg);

    return 0;
}
