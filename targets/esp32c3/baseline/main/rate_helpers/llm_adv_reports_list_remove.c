/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;

typedef uint32_t report_addr_word __attribute__((__may_alias__));
typedef uint16_t report_halfword __attribute__((__may_alias__));
typedef uint32_t (*report_compare_fn)(uint32_t, const uint8_t *);

static uint8_t *report_list(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)*(const report_addr_word *)(env + 204);
}

uint32_t llm_adv_reports_list_remove(uint32_t address, uint32_t type,
                                     uint32_t properties, uint32_t sid)
{
    const uint8_t *env = p_llm_env;
    uint32_t result = address;

    if (report_list(env) == NULL || env[208] == 0)
        return result;

    for (uint32_t i = 0; ; ++i) {
        env = p_llm_env;
        if (i >= env[210])
            return result;

        size_t offset = 14u * i;
        report_compare_fn compare = (report_compare_fn)r_modules_funcs_p[0];
        result = compare(address, report_list(env) + offset);
        if (result == 0)
            continue;

        env = p_llm_env;
        uint8_t *entry = report_list(env) + offset;
        result = (uint32_t)(uintptr_t)entry;
        if (entry[11] != type || entry[10] != properties || entry[12] != sid)
            continue;

        void *(*volatile clear)(void *, int, size_t) = memset;
        result = (uint32_t)(uintptr_t)clear(entry, 0, 6);

        env = p_llm_env;
        entry = report_list(env) + offset;
        *(volatile report_halfword *)(entry + 10) = UINT16_MAX;
        *(volatile uint8_t *)(entry + 12) = UINT8_MAX;
    }
}
