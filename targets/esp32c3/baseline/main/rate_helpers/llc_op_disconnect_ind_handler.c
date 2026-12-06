/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint16_t __attribute__((__may_alias__)) alias_u16;

typedef const uint8_t *(*platform_config_fn)(void *, uint32_t, uint32_t);
typedef uintptr_t (*proc_get_fn)(uint32_t, uint32_t);
typedef void (*proc_error_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*proc_report_fn)(uint32_t, uintptr_t, const char *, uint32_t);
typedef void (*proc_register_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*proc_start_fn)(uint32_t, uint32_t);

uint32_t llc_op_disconnect_ind_handler(void *arg0, uint32_t arg1, uint32_t arg2)
{
    const uint32_t link = arg2 >> 8;
    const volatile alias_u32 *const env_slot =
        (const volatile alias_u32 *)(llc_env + 4u * link);
    platform_config_fn get_config =
        (platform_config_fn)r_plf_funcs_p[56 / 4];
    const uintptr_t saved_env = *env_slot;
    const uint8_t *const config = get_config(arg0, arg1, arg2);

    if (link >= config[13])
        return 0;

    const uintptr_t current_env = *env_slot;
    if (current_env == 0 ||
        (*(const uint8_t *)(current_env + 68u) & 3u) == 3u)
        return 0;

    if ((*(const alias_u16 *)(saved_env + 66u) & 0x0200u) != 0)
        return 2;

    if (((proc_get_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 0) {
        ((proc_error_fn)r_ip_funcs_p[1648 / 4])(link, 0, 0, arg1 + 9u);

        if (((proc_get_fn)r_ip_funcs_p[1656 / 4])(link, 0) != 0) {
            proc_report_fn report = (proc_report_fn)r_plf_funcs_p[12 / 4];
            const uintptr_t proc =
                ((proc_get_fn)r_ip_funcs_p[1656 / 4])(link, 0);
            report(link, proc, "llc_disconnect.c", 465);
        }
    }

    ((proc_register_fn)r_ip_funcs_p[1660 / 4])(link, 0, arg1);
    ((proc_start_fn)r_ip_funcs_p[1380 / 4])(link, 0);
    return 1;
}
