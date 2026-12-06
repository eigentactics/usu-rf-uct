/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t word_alias __attribute__((__may_alias__));
typedef uint16_t half_alias __attribute__((__may_alias__));

uint32_t llm_util_check_adv_report_list_by_hash(uint32_t hash)
{
    typedef unsigned char *(*get_list_fn)(uint32_t);
    typedef uint32_t (*count_fn)(void *);
    typedef unsigned char *(*alloc_fn)(uint32_t, uint32_t);
    typedef uint32_t (*remove_fn)(void *, void *);
    typedef void (*append_fn)(void *, void *);
    typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

    unsigned char *list = ((get_list_fn)r_ip_funcs_p[2340 / 4])(hash);
    unsigned char *node =
        (unsigned char *)(uintptr_t)*(const word_alias *)(list + 0);

    while (node != 0) {
        if (*(const word_alias *)(node + 4) == hash)
            return 1;
        node = (unsigned char *)(uintptr_t)*(const word_alias *)(node + 0);
    }

    uint32_t count = ((count_fn)r_modules_funcs_p[80 / 4])(list);
    if (count < *(const half_alias *)(list + 10)) {
        node = ((alloc_fn)r_modules_funcs_p[288 / 4])(8, 3);
        if (node == 0)
            return 0;
    } else {
        node = (unsigned char *)(uintptr_t)*(const word_alias *)(list + 4);
        if (node == 0)
            return 0;

        if (((remove_fn)r_modules_funcs_p[28 / 4])(list, node) == 0) {
            /* The original .LC0 string is not present in the disassembly. */
            ((assert_fn)r_plf_funcs_p[8 / 4])(0, "llm_scan.c", 1535);
        }
    }

    void **modules = r_modules_funcs_p;
    *(word_alias *)(node + 4) = hash;
    ((append_fn)modules[76 / 4])(list, node);
    return 0;
}
