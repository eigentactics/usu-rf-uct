/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void llm_util_flush_list(void *list);

extern int compare_entry(const void *, const void *, size_t) __asm__("memcmp");
extern void *copy_entry(void *, const void *, size_t) __asm__("memcpy");

typedef uint8_t *(*get_env_fn)(uint32_t, uint32_t, uint32_t);
typedef void *(*alloc_fn)(uint32_t, uint32_t);
typedef void (*list_fn)(void *, void *);
typedef void (*free_fn)(void *);

static volatile uint32_t *word_at(uint8_t *base, size_t offset)
{
    return (volatile uint32_t *)(void *)(base + offset);
}

uint32_t r_llm_update_duplicate_scan_exceptional_list(uint32_t operation,
                                                       uint32_t selector,
                                                       uint32_t data)
{
    if (operation > 2)
        return 12;
    if (operation != 2 && data == 0)
        return 18;

    uint8_t *env = ((get_env_fn)r_ip_funcs_p[2340 / 4])(
        operation, selector, data);
    volatile uint32_t *flags = word_at(env, 40);

    if (operation == 2) {
        *flags &= ~selector;
        if (selector & 1u)
            llm_util_flush_list(env + 44);
        if (selector & 2u)
            llm_util_flush_list(env + 52);
        return 0;
    }

    if (selector > 6)
        return 18;

    uint32_t bit = UINT32_C(1) << selector;
    if (selector >= 2) {
        if (operation == 0)
            *flags |= bit;
        else
            *flags &= ~bit;
        return 0;
    }

    size_t list_offset = selector == 0 ? 44 : 52;
    size_t length = selector == 0 ? 6 : 4;
    const void *key = (const void *)(uintptr_t)data;
    uint32_t link = *word_at(env, list_offset);

    while (link != 0) {
        uint8_t *node = (uint8_t *)(uintptr_t)link;
        if (compare_entry(node + 4, key, length) == 0) {
            if (operation == 0)
                return 0;

            ((list_fn)r_modules_funcs_p[28 / 4])(env + list_offset, node);
            ((free_fn)r_modules_funcs_p[272 / 4])(node);
            break;
        }
        link = *word_at(node, 0);
    }

    if (operation == 0) {
        uint8_t *node = ((alloc_fn)r_modules_funcs_p[288 / 4])(12, 0);
        if (node == NULL)
            return 7;

        void **modules = r_modules_funcs_p;
        copy_entry(node + 4, key, length);
        ((list_fn)modules[76 / 4])(env + list_offset, node);
        *flags |= bit;
    } else {
        if (*word_at(env, 44) == 0)
            *flags &= ~UINT32_C(1);
        if (*word_at(env, 52) == 0)
            *flags &= ~UINT32_C(2);
    }

    return 0;
}
