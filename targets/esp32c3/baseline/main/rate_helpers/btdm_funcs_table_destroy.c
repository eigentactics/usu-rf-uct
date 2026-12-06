/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;

static inline uint32_t release_table(void **table)
{
    void *entry = r_osi_funcs_p[31];
    register uint32_t a0 __asm__("a0") = (uint32_t)(uintptr_t)table;

    /* Preserve the raw a0 value even if the callback is declared void. */
    __asm__ volatile (
        "jalr ra, 0(%1)"
        : "+r"(a0)
        : "r"(entry)
        : "ra", "t0", "t1", "t2", "t3", "t4", "t5", "t6",
          "a1", "a2", "a3", "a4", "a5", "a6", "a7", "memory"
    );
    return a0;
}

uint32_t btdm_funcs_table_destroy(void)
{
    void **table = r_plf_funcs_p;
    if (table != NULL) {
        (void)release_table(table);
        r_plf_funcs_p = NULL;
    }

    table = r_modules_funcs_p;
    if (table != NULL) {
        (void)release_table(table);
        r_modules_funcs_p = NULL;
    }

    table = r_ip_funcs_p;
    if (table == NULL)
        return 0;

    uint32_t result = release_table(table);
    r_ip_funcs_p = NULL;
    return result;
}
