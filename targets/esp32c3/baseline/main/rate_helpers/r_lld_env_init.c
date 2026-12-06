/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_lld_env;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

/* The instruction reads from the symbol itself, not through a pointer. */
extern unsigned char sdk_cfg_priv_opts_bytes[]
    __asm__("sdk_cfg_priv_opts");

typedef void *(*alloc_fn)(size_t);
typedef const unsigned char *(*get_opts_fn)(void);
typedef uint32_t (*init_result_fn)(const unsigned char *);
typedef void (*init_fn)(const unsigned char *);

uint32_t r_lld_env_init(void)
{
    p_lld_env = ((alloc_fn)r_osi_funcs_p[120 / 4])(284);
    if (p_lld_env == NULL)
        return 0;

    const unsigned char *opts =
        ((get_opts_fn)r_plf_funcs_p[240 / 4])();
    if (opts[25] == 2)
        return ((init_result_fn)r_ip_funcs_p[2384 / 4])(opts);

    opts = ((get_opts_fn)r_plf_funcs_p[240 / 4])();
    if (opts[25] == 1 || sdk_cfg_priv_opts_bytes[12] != 0)
        ((init_fn)r_ip_funcs_p[1180 / 4])(opts);

    return 1;
}
