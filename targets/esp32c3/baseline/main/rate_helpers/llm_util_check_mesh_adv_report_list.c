/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*get_env_fn)(uint32_t, uint32_t);
typedef uint32_t (*list_count_fn)(uint32_t);
typedef uint32_t (*alloc_fn)(uint32_t, uint32_t);
typedef uint32_t (*list_extract_fn)(uint32_t, uint32_t);
typedef void (*list_push_fn)(uint32_t, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

typedef uint32_t word_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));

static uint32_t load_word(uint32_t addr)
{
    return *(const word_t *)(uintptr_t)addr;
}

uint32_t llm_util_check_mesh_adv_report_list(uint32_t report_addr,
                                            uint32_t report_len)
{
    if (report_len <= 11u || report_addr == 0u)
        return 0u;

    uint32_t env = ((get_env_fn)r_ip_funcs_p[2340 / 4])(report_addr,
                                                      report_len);
    const uint8_t *report = (const uint8_t *)(uintptr_t)report_addr;
    uint32_t key1 = ((uint32_t)report[2] << 24)
                  | ((uint32_t)report[4] << 16)
                  | ((uint32_t)report[5] << 8)
                  | report[6];
    uint32_t key2 = ((uint32_t)report[7] << 24)
                  | ((uint32_t)report[8] << 16)
                  | ((uint32_t)report[9] << 8)
                  | report[10];
    uint32_t list = env + 16u;

    for (uint32_t entry = load_word(list); entry != 0u;
         entry = load_word(entry)) {
        if (load_word(entry + 4u) == key1 && load_word(entry + 8u) == key2)
            return 1u;
    }

    uint32_t count = ((list_count_fn)r_modules_funcs_p[80 / 4])(list);
    uint32_t limit = *(const halfword_t *)(uintptr_t)(env + 12u);
    uint32_t entry;

    if (count < limit) {
        entry = ((alloc_fn)r_modules_funcs_p[288 / 4])(12u, 3u);
        if (entry == 0u)
            return 0u;
    } else {
        entry = load_word(env + 20u);
        if (entry == 0u)
            return 0u;

        if (((list_extract_fn)r_modules_funcs_p[28 / 4])(list, entry) == 0u)
            ((assert_fn)r_plf_funcs_p[8 / 4])(0u, "llm_scan.c", 1470u);
    }

    *(word_t *)(uintptr_t)(entry + 4u) = key1;
    *(word_t *)(uintptr_t)(entry + 8u) = key2;
    ((list_push_fn)r_modules_funcs_p[76 / 4])(list, entry);
    return 0u;
}
