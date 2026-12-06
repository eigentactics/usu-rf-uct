/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t co_null_bdaddr[];
extern uint32_t llm_is_non_con_legacy_act_ongoing_check(void);

uint32_t hci_le_set_rand_addr_cmd_handler(uint32_t addr, uint32_t opcode)
{
    typedef uint32_t (*addr_compare_fn)(const void *, const void *);
    typedef void (*cmd_complete_fn)(uint32_t, uint32_t);

    uint32_t status = 0x0c;

    if (llm_is_non_con_legacy_act_ongoing_check() == 0) {
        const void *random_addr = (const void *)(uintptr_t)addr;
        addr_compare_fn compare = (addr_compare_fn)r_modules_funcs_p[0];

        status = 0x12;
        if (compare(random_addr, co_null_bdaddr) == 0) {
            void *(*volatile copy_addr)(void *, const void *, size_t) = memcpy;
            copy_addr((uint8_t *)p_llm_env + 18, random_addr, 6);
            status = 0;
        }
    }

    ((cmd_complete_fn)r_ip_funcs_p[1208 / 4])(opcode, status);
    return 0;
}
