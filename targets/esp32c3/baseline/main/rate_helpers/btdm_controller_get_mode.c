/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t btdm_controller_get_mode(void)
{
    typedef void *(*get_config_fn)(void);
    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[14];
    const unsigned char *config = get_config();
    return config[12];
}
