/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t h4tl_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint16_t env_halfword_t __attribute__((__may_alias__));
typedef uint32_t env_word_t __attribute__((__may_alias__));

typedef void (*event_clear_fn)(uint32_t);
typedef void (*acl_header_extract_fn)(uint8_t *, uint8_t *);
typedef uint32_t (*acl_buffer_alloc_fn)(uint32_t, uint32_t);
typedef void (*acl_data_ind_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*acl_buffer_address_fn)(uint32_t);
typedef uint32_t (*env_handler_fn)(uint8_t *);
typedef uint32_t (*payload_read_fn)(uint8_t *, uint32_t);

uint32_t r_h4tl_acl_hdr_rx_evt_handler(void)
{
    uint8_t *env = h4tl_env;

    ((event_clear_fn)r_modules_funcs_p[59])(11);
    ((acl_header_extract_fn)r_modules_funcs_p[31])(env, env + 10);

    uint32_t length = *(env_halfword_t *)(env + 12);
    uint32_t handle_flags = *(env_halfword_t *)(env + 10);

    if (length == 0) {
        ((acl_data_ind_fn)r_ip_funcs_p[1])(handle_flags, 0, 0);
        return ((env_handler_fn)r_modules_funcs_p[30])(env);
    }

    uint32_t buffer = ((acl_buffer_alloc_fn)r_ip_funcs_p[0])(
        handle_flags, length);
    *(env_halfword_t *)(env + 8) = (uint16_t)buffer;

    uint32_t address = 0;
    if (buffer != 0)
        address = ((acl_buffer_address_fn)r_plf_funcs_p[47])(buffer);

    *(env_word_t *)(env + 4) = address;

    if (address == 0)
        return ((env_handler_fn)r_modules_funcs_p[25])(env);

    length = *(env_halfword_t *)(env + 12);
    return ((payload_read_fn)r_modules_funcs_p[29])(env, length);
}
