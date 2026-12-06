/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void *p_llm_env;
extern void **bt_rf_coex_hooks_p;

typedef void *(*platform_get_fn)(void *, void *);
typedef uint32_t (*platform_assert_fn)(uint32_t, uint32_t,
                                      const char *, uint32_t);
typedef uint32_t (*coex_hook_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t lld_init_end_ind_pre_handler(void *arg0, void *arg1)
{
    platform_get_fn get = (platform_get_fn)r_plf_funcs_p[14];
    uint32_t index = *(const unsigned char *)arg1;
    const unsigned char *platform = get(arg0, arg1);
    uint32_t result = (uint32_t)(uintptr_t)platform;

    if (index >= platform[13]) {
        platform_assert_fn report = (platform_assert_fn)r_plf_funcs_p[3];
        result = report(index, 0, "llm_init.c", 75);
    }

    const unsigned char *env = p_llm_env;
    const unsigned char *entries =
        (const unsigned char *)(uintptr_t)load_le32(env + 8);
    const unsigned char *entry = entries + 68u * index;

    if (entry[64] == 5 && load_le32(entry) != 0) {
        void **hooks = bt_rf_coex_hooks_p;
        if (hooks != 0) {
            coex_hook_fn hook = (coex_hook_fn)hooks[0];
            if (hook != 0)
                result = hook(index, env[215] == 2 ? 3u : 1u, 0);
        }
    }

    return result;
}
