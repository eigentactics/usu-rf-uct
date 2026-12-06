/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*activity_lookup_fn)(uint32_t, void *, void *);
typedef uint32_t (*context_lookup_fn)(void *, void *, void *);
typedef const void *(*platform_config_fn)(void);

uint32_t r_bt_rma_get_ant_by_act(void *context, uint32_t activity,
                                void *out_first, void *out_second)
{
    uint32_t result =
        ((activity_lookup_fn)r_modules_funcs_p[119])(activity, out_first,
                                                      out_second);
    if (result != 0)
        return result;

    result = ((context_lookup_fn)r_modules_funcs_p[116])(context, out_first,
                                                         out_second);
    if (result != 0)
        return result;

    if (out_first != 0) {
        const unsigned char *config =
            ((platform_config_fn)r_plf_funcs_p[14])();
        *(unsigned char *)out_first = config[28];
        result = (uint32_t)(uintptr_t)config;
    }

    if (out_second != 0) {
        const unsigned char *config =
            ((platform_config_fn)r_plf_funcs_p[14])();
        *(unsigned char *)out_second = config[29];
        result = (uint32_t)(uintptr_t)config;
    }

    return result;
}
