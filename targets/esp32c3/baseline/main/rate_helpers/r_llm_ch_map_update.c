/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

/* The instructions address the symbol itself, not a pointer stored there. */
extern const uint8_t llm_priv_cfg[] __asm__("sdk_cfg_priv_opts");

typedef uint16_t llm_u16_alias __attribute__((__may_alias__));
typedef uint32_t llm_u32_alias __attribute__((__may_alias__));

static inline uint16_t llm_load_u16(const void *p)
{
    return *(const llm_u16_alias *)p;
}

static inline uint32_t llm_load_u32(const void *p)
{
    return *(const llm_u32_alias *)p;
}

static inline uint8_t *llm_activity(unsigned index)
{
    const uint8_t *env = p_llm_env;
    uintptr_t base = llm_load_u32(env + 8);
    return (uint8_t *)(base + 68u * index);
}

uint32_t r_llm_ch_map_update(void)
{
    uint32_t now = ((uint32_t (*)(void))r_ip_funcs_p[612 / 4])();
    uint8_t *env = p_llm_env;
    uint8_t *assessment = ((uint8_t *(*)(void))r_ip_funcs_p[556 / 4])();
    const uint8_t *current_env = p_llm_env;
    uint32_t reset_age = llm_load_u16(llm_priv_cfg + 18);
    uint32_t restore_age = llm_load_u16(llm_priv_cfg + 20);
    int threshold = (int8_t)llm_priv_cfg[24];
    uint8_t *map = env + 29;
    const uint8_t *allowed = env + 24;

    for (unsigned channel = 0; channel < 37; ++channel) {
        unsigned byte = channel >> 3;
        uint8_t bit = (uint8_t)(1u << (channel & 7u));

        if (!(allowed[byte] & bit)) {
            map[byte] &= (uint8_t)~bit;
        } else if (current_env[217] != 0) {
            uint32_t age =
                (now - llm_load_u32(assessment + 4u * channel)) & 0x0fffffffu;
            if (age >= reset_age) {
                assessment[148 + channel] = 0;
                if (age > restore_age)
                    map[byte] |= bit;
            } else if ((int8_t)assessment[148 + channel] <= threshold) {
                map[byte] &= (uint8_t)~bit;
            }
        }
    }

    uint32_t count =
        ((uint32_t (*)(const uint8_t *))r_modules_funcs_p[12 / 4])(map);
    if (count <= 1) {
        for (unsigned channel = 0; channel < 37; ++channel) {
            unsigned byte = channel >> 3;
            uint8_t bit = (uint8_t)(1u << (channel & 7u));

            if ((allowed[byte] & bit) && !(map[byte] & bit)) {
                map[byte] |= bit;
                if (++count == 2)
                    break;
            }
        }
    }

    ((void (*)(const uint8_t *))r_ip_funcs_p[564 / 4])(map);

    unsigned restart_timer = 0;
    for (unsigned index = 0;; ++index) {
        const uint8_t *limits =
            ((const uint8_t *(*)(void))r_plf_funcs_p[56 / 4])();

        if (index >= limits[13]) {
            if (restart_timer) {
                uint32_t delay = 100u * llm_load_u16(llm_priv_cfg + 16);
                return ((uint32_t (*)(uint16_t, uint16_t, uint32_t))
                        r_modules_funcs_p[196 / 4])(4, 0, delay);
            }
            ((uint8_t *)p_llm_env)[34] = 0;
            return (uint32_t)(uintptr_t)limits;
        }

        const uint8_t *activity = llm_activity(index);
        if (activity[64] == 9 && activity[40] == 0) {
            ((void (*)(uint16_t, uint16_t, uint16_t))
             r_modules_funcs_p[228 / 4])(2, (uint16_t)((index << 8) | 1u), 0);
            restart_timer = 1;
        }

        activity = llm_activity(index);
        if (activity[64] == 12) {
            const uint8_t *config =
                ((const uint8_t *(*)(void))r_plf_funcs_p[240 / 4])();
            if (config[24] == 0)
                ((void (*)(int, const char *, int))r_plf_funcs_p[8 / 4])
                    (0, "llm.c", 1332);

            ((void (*)(uint8_t, const uint8_t *))r_ip_funcs_p[712 / 4])
                ((uint8_t)index, map);
        }
    }
}
