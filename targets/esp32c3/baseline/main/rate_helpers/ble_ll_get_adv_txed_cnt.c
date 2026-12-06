/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t ble_ll_get_adv_txed_cnt(void)
{
    typedef const void *(*get_env_fn)(void);
    get_env_fn get_env = (get_env_fn)r_ip_funcs_p[581]; /* Byte offset 0x914. */
    const unsigned char *env = get_env();

    return *(const volatile uint32_t *)(env + 12);
}
