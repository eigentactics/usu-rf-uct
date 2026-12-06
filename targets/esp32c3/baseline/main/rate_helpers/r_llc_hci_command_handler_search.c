/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llc_hci_command_handler_search(void *arg)
{
    typedef const unsigned char *(*table_getter_t)(void *);
    table_getter_t get_table = (table_getter_t)r_ip_funcs_p[398];
    const unsigned char *table = get_table(arg);
    const uintptr_t key = (uintptr_t)arg;

    for (unsigned int i = 0; i < 19; ++i) {
        const unsigned char *entry = table + 8u * i;
        const uint32_t opcode = (uint32_t)entry[0]
                              | ((uint32_t)entry[1] << 8);

        if (opcode == key) {
            return (uint32_t)entry[4]
                 | ((uint32_t)entry[5] << 8)
                 | ((uint32_t)entry[6] << 16)
                 | ((uint32_t)entry[7] << 24);
        }
    }

    return 0;
}
