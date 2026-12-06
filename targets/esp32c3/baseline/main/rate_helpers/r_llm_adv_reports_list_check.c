/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;

/* Use the external memcpy symbol even with compiler builtins enabled. */
extern void *adv_report_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef uint16_t __attribute__((__may_alias__)) report_u16;
typedef uint32_t __attribute__((__may_alias__)) report_u32;
typedef uint32_t (*report_address_compare)(const void *, const void *);

static uint8_t *report_env(void)
{
    return *(void *volatile *)&p_llm_env;
}

static uint8_t *report_list(const uint8_t *env)
{
    return (uint8_t *)(uintptr_t)
        *(const volatile report_u32 *)(env + 204);
}

uint32_t r_llm_adv_reports_list_check(uint32_t address, uint32_t address_type,
                                      uint32_t report_type, uint32_t sid,
                                      uint32_t data_id, uint32_t report_value)
{
    const void *addr = (const void *)(uintptr_t)address;
    const uint8_t *env = report_env();

    if (report_list(env) == NULL ||
        *(const volatile uint8_t *)(env + 208) == 0)
        return 0;

    for (uint32_t i = 0; ; ++i) {
        env = report_env();
        uint32_t count = *(const volatile uint8_t *)(env + 210);
        uint8_t *list = report_list(env);

        if (i >= count) {
            uint32_t index = *(const volatile uint8_t *)(env + 209);
            volatile uint8_t *entry = adv_report_memcpy(list + 14u * index,
                                                        addr, 6);
            volatile uint8_t *current_env = report_env();

            entry[10] = (uint8_t)report_type;
            entry[11] = (uint8_t)address_type;
            entry[12] = (uint8_t)sid;
            *(volatile report_u16 *)(entry + 6) = (uint16_t)data_id;
            *(volatile report_u16 *)(entry + 8) = (uint16_t)report_value;

            uint8_t next = current_env[209];
            uint8_t capacity = current_env[208];
            next = (uint8_t)(next + 1u);
            current_env[209] = next == capacity ? 0 : next;

            uint8_t used = current_env[210];
            if (used < capacity)
                current_env[210] = (uint8_t)(used + 1u);
            return 0;
        }

        uint32_t offset = 14u * i;
        report_address_compare compare =
            (report_address_compare)(uintptr_t)r_modules_funcs_p[0];
        uint32_t result = compare(addr, list + offset);
        if (result == 0)
            continue;

        volatile uint8_t *entry = report_list(report_env()) + offset;
        if (entry[11] != address_type ||
            entry[10] != report_type ||
            entry[12] != sid)
            continue;

        if (sid != 255u && *(volatile report_u16 *)(entry + 6) != data_id) {
            *(volatile report_u16 *)(entry + 6) = (uint16_t)data_id;
            if (report_value <= 5u)
                return 0;
        } else {
            if (report_value <= 5u)
                return result;
            result = 0;
        }

        if (*(volatile report_u16 *)(entry + 8) == report_value)
            return (result ^ 1u) & 0xffu;

        *(volatile report_u16 *)(entry + 8) = (uint16_t)report_value;
        return 0;
    }
}
