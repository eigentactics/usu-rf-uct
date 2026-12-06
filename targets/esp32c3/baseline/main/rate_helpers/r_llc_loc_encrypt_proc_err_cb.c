/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *llc_env_ptr_t __attribute__((__may_alias__));
typedef uint32_t (*encrypt_continue_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*platform_error_fn)(uint32_t, uint32_t,
                                      const char *, uint32_t);

uint32_t r_llc_loc_encrypt_proc_err_cb(uint32_t link_id,
                                      uint32_t error_type,
                                      void *error_data)
{
    const uint8_t *env =
        *(const volatile llc_env_ptr_t *)(llc_env + (link_id << 2));
    const uint8_t *data = error_data;
    uint32_t status;

    switch (error_type) {
    case 0:
        status = data[0];
        break;
    case 1:
        status = 26;
        break;
    case 2:
        status = data[1];
        break;
    case 3:
        if (data[1] == 3) {
            status = data[2];
        } else {
            if ((env[68] & 3u) == 0)
                return link_id;
            status = 61;
        }
        break;
    default:
        return ((platform_error_fn)r_plf_funcs_p[3])(
            link_id, error_type, "llc_encrypt.c", 1516);
    }

    return ((encrypt_continue_fn)r_ip_funcs_p[357])(link_id, 9, status);
}
