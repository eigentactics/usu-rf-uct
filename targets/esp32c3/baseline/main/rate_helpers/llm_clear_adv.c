/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*adv_handle_to_id_fn)(uint32_t, uint32_t);
typedef const uint8_t *(*platform_lookup_fn)(uint32_t);
typedef void (*adv_release_fn)(uint32_t);

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t llm_clear_adv(void)
{
    uint8_t *env = p_llm_env;

    if (env[215] == 2)
        return 12;

    env[215] = 1;

    uint32_t id = ((adv_handle_to_id_fn)r_ip_funcs_p[1348 / 4])(255, 0);

    /* The platform call receives the lookup result still in a0. */
    const uint8_t *config =
        ((platform_lookup_fn)r_plf_funcs_p[56 / 4])(id);

    if (id >= config[13])
        return 0;

    env = p_llm_env;
    uint32_t entry_addr = load_le32(env + 8) + id * 68u;
    const uint8_t *entry = (const uint8_t *)(uintptr_t)entry_addr;

    if (entry[64] != 1)
        return 12;

    ((adv_release_fn)r_ip_funcs_p[1360 / 4])(id);
    return 0;
}
