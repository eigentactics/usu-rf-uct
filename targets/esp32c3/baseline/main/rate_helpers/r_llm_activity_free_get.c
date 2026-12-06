/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

/* Keep this as an external call even when memset is a compiler builtin. */
extern void *llm_memset(void *, int, size_t) __asm__("memset");

typedef const uint8_t *(*llm_config_fn)(void);
typedef void (*llm_activity_fn)(uint32_t);
typedef uint8_t *llm_activity_base __attribute__((__may_alias__));
typedef uint16_t llm_halfword __attribute__((__may_alias__));

uint32_t r_llm_activity_free_get(uint32_t output_address)
{
    volatile uint8_t *const output =
        (volatile uint8_t *)(uintptr_t)output_address;
    uint8_t index = 0;

    for (;;) {
        *output = index;
        const volatile uint8_t *config =
            ((llm_config_fn)r_plf_funcs_p[14])();
        if (index >= config[13])
            break;

        index = *output;
        uint8_t *const env = (uint8_t *)p_llm_env;
        llm_activity_base volatile *const base_field =
            (llm_activity_base volatile *)(env + 8);
        uint8_t *const record = *base_field + 68u * index;

        if (*(const volatile uint8_t *)(record + 64) == 0) {
            llm_memset(record + 40, 0, 24);

            index = *output;
            uint8_t *const base = *base_field;
            *(volatile llm_halfword *)(base + 68u * index + 48) = 1650;

            index = *output;
            *(volatile llm_halfword *)(base + 68u * index + 58) = 1650;

            index = *output;
            *(volatile llm_halfword *)(base + 68u * index + 48) = 1650;

            index = *output;
            *(volatile uint32_t *)((uintptr_t)0x6003132cu + 4u * index) = 0;

            ((llm_activity_fn)r_modules_funcs_p[118])(index);
            ((llm_activity_fn)r_modules_funcs_p[128])(index);
            break;
        }

        index = (uint8_t)(index + 1u);
    }

    void **const platform = r_plf_funcs_p;
    const uint8_t final_index = *output;
    const volatile uint8_t *config = ((llm_config_fn)platform[14])();
    return final_index < config[13] ? 0u : 7u;
}
