/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct __attribute__((__may_alias__)) {
    uint8_t reserved_0[204];
    uint8_t *reports;
    uint8_t enabled;
    uint8_t reserved_209;
    uint8_t count;
} llm_env_view;

typedef uint16_t __attribute__((__may_alias__)) alias_u16;

_Static_assert(offsetof(llm_env_view, reports) == 204, "reports offset");
_Static_assert(offsetof(llm_env_view, enabled) == 208, "enabled offset");
_Static_assert(offsetof(llm_env_view, count) == 210, "count offset");

extern llm_env_view *volatile p_llm_env;
extern uint32_t r_co_bdaddr_compare(const void *left, const void *right);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

/* Keep this as an external call rather than an inline builtin expansion. */
extern void *report_memset(void *dst, int value, size_t size)
    __asm__("memset");

/* The original has no defined return value. */
void llm_adv_reports_list_remove(const void *address, uint32_t match_11,
                                 uint32_t match_10, uint32_t match_12)
{
    llm_env_view *env = p_llm_env;
    if (env->reports == NULL || env->enabled == 0)
        return;

    for (uint32_t i = 0; ; ++i) {
        env = p_llm_env;
        if (i >= env->count)
            return;

        const uint32_t offset = 14u * i;
        if (r_co_bdaddr_compare(address, env->reports + offset) == 0)
            continue;

        env = p_llm_env;
        uint8_t *entry = env->reports + offset;
        if (entry[11] != match_11 ||
            entry[10] != match_10 ||
            entry[12] != match_12)
            continue;

        report_memset(entry, 0, 6);

        env = p_llm_env;
        entry = env->reports + offset;
        *(volatile alias_u16 *)(entry + 10) = UINT16_MAX;
        *(volatile uint8_t *)(entry + 12) = UINT8_MAX;

        r_ble_log_internal_x1(UINT32_C(0x20c10217),
                             ((uint32_t)env->count << 8) | i);
    }
}
