/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct __attribute__((__may_alias__)) {
    uint8_t address[6];
    uint16_t value6;
    uint16_t value8;
    uint8_t key10;
    uint8_t key11;
    uint8_t key12;
    uint8_t reserved13;
} adv_report_entry;

typedef struct __attribute__((__may_alias__)) {
    uint8_t reserved[204];
    adv_report_entry *entries;
    uint8_t capacity;
    uint8_t next;
    uint8_t count;
} adv_report_env;

_Static_assert(sizeof(adv_report_entry) == 14, "report entry stride");
_Static_assert(offsetof(adv_report_env, entries) == 204, "entries offset");
_Static_assert(offsetof(adv_report_env, capacity) == 208, "capacity offset");
_Static_assert(offsetof(adv_report_env, next) == 209, "next offset");
_Static_assert(offsetof(adv_report_env, count) == 210, "count offset");

extern volatile adv_report_env * volatile p_llm_env;
extern uint32_t r_co_bdaddr_compare(const void *left, const void *right);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t x1, uint32_t x2);

/* Keep the external memcpy call even when compiling with builtins enabled. */
extern void *adv_report_copy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

uint32_t r_llm_adv_reports_list_check(const void *address,
                                      uint32_t key11, uint32_t key10,
                                      uint32_t key12, uint32_t value6,
                                      uint32_t value8)
{
    volatile adv_report_env *env = p_llm_env;

    if (env->entries == NULL || env->capacity == 0)
        return 0;

    for (uint32_t i = 0; ; ++i) {
        env = p_llm_env;
        uint32_t count = env->count;
        adv_report_entry *entries = env->entries;

        if (i >= count) {
            uint32_t slot = env->next;
            volatile adv_report_entry *entry =
                adv_report_copy(&entries[slot], address, 6);

            env = p_llm_env;
            entry->key10 = (uint8_t)key10;
            entry->key11 = (uint8_t)key11;
            entry->key12 = (uint8_t)key12;
            entry->value6 = (uint16_t)value6;
            entry->value8 = (uint16_t)value8;

            r_ble_log_internal_x2(
                UINT32_C(0x20c1021c),
                (value8 << 16) | value6,
                (key12 << 24) | (key11 << 16) | (key10 << 8) | env->next);

            env = p_llm_env;
            uint8_t next = env->next;
            uint8_t capacity = env->capacity;
            next = (uint8_t)(next + 1u);
            env->next = next == capacity ? 0 : next;

            uint8_t used = env->count;
            if (used < capacity)
                env->count = (uint8_t)(used + 1u);
            return 0;
        }

        uint32_t result = r_co_bdaddr_compare(address, &entries[i]);
        if (result == 0)
            continue;

        env = p_llm_env;
        volatile adv_report_entry *entry = &env->entries[i];
        if (entry->key11 != key11 ||
            entry->key10 != key10 ||
            entry->key12 != key12)
            continue;

        if (key12 != UINT32_C(255) && entry->value6 != value6) {
            entry->value6 = (uint16_t)value6;
            if (value8 <= 5u)
                return 0;
        } else {
            if (value8 <= 5u)
                return result;
            result = 0;
        }

        if (entry->value8 == value8)
            return (uint8_t)(result ^ 1u);

        entry->value8 = (uint16_t)value8;
        return 0;
    }
}
