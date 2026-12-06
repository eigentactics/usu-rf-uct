/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t TASK_DESC_LLM[];
extern uint8_t le_default_evt_mask[];
extern uint8_t co_default_bdaddr[];
extern uint8_t rwip_param[];
extern void *p_llm_env;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern void llm_exception_list_init(void);
extern void llm_duplicate_list_init(void);

/* Use alternate C identifiers to retain the external memory calls. */
extern void *llm_memset(void *, int, size_t) __asm__("memset");
extern void *llm_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint8_t *(*get_config_fn)(void);
typedef uint32_t (*param_get_fn)(uint32_t, uint8_t *, uint8_t *);
typedef uint32_t (*task_create_fn)(uint32_t, const void *);
typedef void (*release_fn)(void *);
typedef void (*timer_clear_fn)(uint32_t, uint32_t);
typedef void (*ip_cleanup_fn)(uint8_t *);

static uint32_t load_word(const uint8_t *base, size_t offset)
{
    return *(const alias_u32 *)(base + offset);
}

static void store_word(uint8_t *base, size_t offset, uint32_t value)
{
    *(alias_u32 *)(base + offset) = value;
}

static void store_half(uint8_t *base, size_t offset, uint16_t value)
{
    *(alias_u16 *)(base + offset) = value;
}

static uint8_t *get_platform_config(void)
{
    return ((get_config_fn)r_plf_funcs_p[240 / 4])();
}

static uint8_t get_activity_count(void)
{
    return ((get_config_fn)r_plf_funcs_p[56 / 4])()[13];
}

static uint32_t get_param(uint32_t id, uint8_t *length, uint8_t *value)
{
    param_get_fn get = (param_get_fn)(uintptr_t)load_word(rwip_param, 0);
    return get(id, length, value);
}

uint32_t r_llm_init(uint32_t mode)
{
    uint8_t *env;
    uint8_t *activities;
    uint8_t *config;
    uint32_t saved_word;
    uint8_t saved_byte;
    uint8_t param[3];
    uint32_t status;

    if (mode == 0)
        return ((task_create_fn)r_modules_funcs_p[356 / 4])(0, TASK_DESC_LLM);

    if (mode == 2) {
        uint8_t i = 0;

        while (i < get_activity_count()) {
            uint8_t *table =
                (uint8_t *)(uintptr_t)load_word(p_llm_env, 8);
            uint32_t entry = load_word(table, (size_t)i * 68u);

            if (entry != 0)
                ((release_fn)r_modules_funcs_p[216 / 4])(
                    (void *)(uintptr_t)(entry - 12u));

            ++i;
        }

        ((timer_clear_fn)r_modules_funcs_p[184 / 4])(4, 0);
        ((timer_clear_fn)r_modules_funcs_p[184 / 4])(6, 0);
    } else if (mode != 1) {
        return mode;
    }

    activities = (uint8_t *)(uintptr_t)load_word(p_llm_env, 8);
    llm_memset(activities, 0, (size_t)get_activity_count() * 68u);

    env = p_llm_env;
    if (load_word(env, 204) != 0 && env[215] == 2) {
        config = get_platform_config();
        if (config[35] != 0)
            ((ip_cleanup_fn)r_ip_funcs_p[1340 / 4])(config);
    }

    env = p_llm_env;
    saved_byte = env[208];
    saved_word = load_word(env, 204);
    llm_memset(env, 0, 220);

    env = p_llm_env;
    store_word(env, 8, (uint32_t)(uintptr_t)activities);
    env[208] = saved_byte;
    store_word(env, 204, saved_word);

    if (get_platform_config()[35] != 0) {
        llm_exception_list_init();
        llm_duplicate_list_init();
    }

    env = p_llm_env;
    store_half(env, 196, 900);
    store_word(env, 156, UINT32_C(0x0148001b));
    store_half(env, 162, 1799);
    llm_memcpy(env, le_default_evt_mask, 8);

    env = p_llm_env;
    llm_memset(env + 24, 255, 4);
    env[28] = 31;
    llm_memset(env + 29, 255, 4);
    env[33] = 31;

    param[0] = 6;
    if (get_param(1, &param[0], env + 12) != 0)
        llm_memcpy((uint8_t *)p_llm_env + 12, co_default_bdaddr, 6);

    param[0] = 32;
    get_param(128, &param[0], (uint8_t *)p_llm_env + 164);

    param[0] = 1;
    status = get_param(21, &param[0], &param[1]);
    ((uint8_t *)p_llm_env)[216] = status != 0 ? 1 : (param[1] & 1u);

    param[0] = 1;
    status = get_param(25, &param[0], &param[2]);
    ((uint8_t *)p_llm_env)[217] = status != 0 ? 1 : (param[2] & 1u);

    if (get_platform_config()[25] == 2)
        ((uint8_t *)p_llm_env)[217] = 0;

    if (get_platform_config()[27] == 0) {
        env = p_llm_env;
        env[217] = 0;
        env[34] = 1;
    }

    param[0] = 1;
    status = get_param(22, &param[0], (uint8_t *)p_llm_env + 213);
    if (status != 0)
        ((uint8_t *)p_llm_env)[213] = 1;

    return status;
}
