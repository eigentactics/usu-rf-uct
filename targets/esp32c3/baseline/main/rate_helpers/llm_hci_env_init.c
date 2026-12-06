/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_osi_funcs_p;
extern void *llm_hci_command_handler_tab;
extern uint8_t llm_hci_command_handler_tab_ro[];

extern void *llm_hci_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint32_t llm_hci_env_init(void)
{
    typedef void *(*alloc_fn)(size_t);
    enum { TABLE_SIZE = 608, ALLOC_SLOT = 120 / 4 };

    alloc_fn allocate = (alloc_fn)r_osi_funcs_p[ALLOC_SLOT];
    void *table = allocate(TABLE_SIZE);

    llm_hci_command_handler_tab = table;
    if (table == NULL)
        return 0;

    llm_hci_memcpy(table, llm_hci_command_handler_tab_ro, TABLE_SIZE);
    return 1;
}
