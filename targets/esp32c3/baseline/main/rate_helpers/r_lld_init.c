/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t aa_gen[];
extern uint8_t lld_rpa_renew_env[];
extern void *p_lld_env;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t rwip_param[];
extern const uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

extern uint32_t lld_rpa_res_list_init(uint32_t);

/* Keep the three libc operations as external calls. */
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

typedef uint16_t halfword __attribute__((__may_alias__));
typedef uint32_t word __attribute__((__may_alias__));
typedef uint32_t (*param_get_fn)(uint32_t, uint8_t *, void *);
typedef const uint8_t *(*config_get_fn)(void);
typedef void (*config_init_fn)(const uint8_t *);
typedef void (*mode_init_fn)(uint32_t);
typedef uint32_t (*word_call_fn)(uint32_t);

#define SLOT(table, offset, type) ((type)((table)[(offset) / 4u]))

static inline const uint8_t *get_config(void)
{
    return SLOT(r_plf_funcs_p, 240, config_get_fn)();
}

static inline param_get_fn get_param_reader(void)
{
    return (param_get_fn)(uintptr_t)*(const word *)(const void *)rwip_param;
}

uint32_t r_lld_init(uint32_t mode)
{
    if (mode == 1u || mode == 2u) {
        _Alignas(8) uint8_t saved[24];
        uint8_t length;
        uint8_t *env;
        const uint8_t *config;
        uint16_t accuracy;
        uint16_t accuracy_code;

        if (mode == 2u) {
            uint32_t renew = *(const word *)(const void *)lld_rpa_renew_env;
            if (renew != 0u) {
                typedef void (*release_fn)(void *);
                SLOT(r_modules_funcs_p, 272, release_fn)(
                    (void *)(uintptr_t)renew);
            }
        }

        env = p_lld_env;
        call_memcpy(saved, env + 260, sizeof saved);
        call_memset(env, 0, 284);
        call_memcpy((uint8_t *)p_lld_env + 260, saved, sizeof saved);

        config = get_config();
        if (config[25] == 2u) {
            SLOT(r_ip_funcs_p, 2376, config_init_fn)(config);
        } else {
            config = get_config();
            if (config[25] == 1u || sdk_cfg_priv_opts_bytes[12] != 0u)
                SLOT(r_ip_funcs_p, 1188, config_init_fn)(config);
        }

        env = p_lld_env;
        for (unsigned i = 0; i < 38u; ++i)
            ((volatile uint8_t *)env)[219u + i] = (uint8_t)i;
        *(volatile word *)(void *)lld_rpa_renew_env = 0;

        length = 2;
        if (get_param_reader()(7, &length, env + 212) != 0u)
            *(volatile halfword *)(void *)((uint8_t *)p_lld_env + 212) = 500;

        env = p_lld_env;
        accuracy = *(const volatile halfword *)(const void *)(env + 212);
        if (accuracy <= 20u)
            accuracy_code = 7;
        else if (accuracy <= 30u)
            accuracy_code = 6;
        else if (accuracy <= 50u)
            accuracy_code = 5;
        else if (accuracy <= 75u)
            accuracy_code = 4;
        else if (accuracy <= 100u)
            accuracy_code = 3;
        else if (accuracy <= 150u)
            accuracy_code = 2;
        else
            accuracy_code = (uint16_t)(accuracy <= 250u);

        *(volatile halfword *)(void *)(env + 214) = accuracy_code;
        length = 1;
        (void)get_param_reader()(133, &length, env + 218);

        typedef uint32_t (*random_fn)(void);
        volatile uint8_t *generator = aa_gen;
        generator[0] = (uint8_t)SLOT(r_osi_funcs_p, 136, random_fn)();
        generator[1] = 0;
        generator[2] = 0;
    }

    SLOT(r_ip_funcs_p, 568, mode_init_fn)(mode);
    SLOT(r_ip_funcs_p, 448, mode_init_fn)(mode);

    if (get_config()[24] != 0u)
        SLOT(r_ip_funcs_p, 760, mode_init_fn)(mode);
    if (get_config()[35] != 0u)
        SLOT(r_ip_funcs_p, 1024, mode_init_fn)(mode);
    if (get_config()[24] != 0u)
        SLOT(r_ip_funcs_p, 344, mode_init_fn)(mode);
    if (get_config()[34] != 0u)
        SLOT(r_ip_funcs_p, 1136, mode_init_fn)(mode);
    if (get_config()[31] != 0u)
        SLOT(r_ip_funcs_p, 524, mode_init_fn)(mode);

    /* The original forwards a0 between these calls. */
    uint32_t result = SLOT(r_ip_funcs_p, 868, word_call_fn)(mode);
    result = SLOT(r_ip_funcs_p, 624, word_call_fn)(result);
    return lld_rpa_res_list_init(result);
}
