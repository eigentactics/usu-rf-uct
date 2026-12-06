/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern uint8_t g_bt_plf_log_level[];
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef void *(*platform_callback)(void *, void *);

uint32_t r_lld_adv_coex_check_ext_adv_synced(void *arg)
{
    const uintptr_t id = (uintptr_t)arg;
    void *callback_arg = arg;
    uint8_t *match = 0;
    uint32_t i = 0;

    for (;;) {
        platform_callback callback = (platform_callback)r_plf_funcs_p[14];
        callback_arg = callback(callback_arg, arg);

        if (i >= ((const uint8_t *)callback_arg)[13])
            break;

        uint32_t entry_word =
            *(const alias_u32 *)(const void *)(lld_adv_env + 4u * i);
        uint8_t *entry = (uint8_t *)(uintptr_t)entry_word;

        if (entry != 0 && entry[136] == id && id != 255u)
            match = entry;

        i = (i + 1u) & 255u;
    }

    if (match != 0) {
        uint32_t synced = match[150];
        match[150] = 0;
        return synced;
    }

    int32_t log_level =
        (int32_t)*(const alias_u32 *)(const void *)g_bt_plf_log_level;
    if (log_level > 1)
        ets_printf("ext_adv unfound for per_adv: %d\n", (int)(intptr_t)arg);

    return 0;
}
