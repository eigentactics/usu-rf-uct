/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t llc_env[];

typedef const uint8_t *(*platform_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*proc_check_fn)(uint32_t, uint32_t);
typedef void (*proc_register_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*proc_continue_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t f_llc_op_le_ping_ind_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    uint32_t link_id = arg2 >> 8;
    const uint8_t *platform =
        ((platform_fn)r_plf_funcs_p[56 / 4])(arg0, arg1, arg2);

    if (link_id >= platform[13])
        return 0;

    uint32_t env_addr = load_le32(llc_env + 4 * link_id);
    if (env_addr == 0)
        return 0;

    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    if ((env[68] & 3u) == 3u)
        return 0;

    if (((proc_check_fn)r_ip_funcs_p[1656 / 4])(link_id, 0) != 0)
        return 2;

    ((proc_register_fn)r_ip_funcs_p[1660 / 4])(link_id, 0, arg1);
    ((proc_continue_fn)r_ip_funcs_p[1544 / 4])(link_id, 0, 0);
    return 1;
}
