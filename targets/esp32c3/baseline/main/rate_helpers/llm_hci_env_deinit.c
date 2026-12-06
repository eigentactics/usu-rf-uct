/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *llm_hci_command_handler_tab;
extern void **r_osi_funcs_p;

uint32_t llm_hci_env_deinit(void)
{
    void *table = llm_hci_command_handler_tab;

    if (table == 0)
        return 0;

    uint32_t (*deinit)(void *) =
        (uint32_t (*)(void *))r_osi_funcs_p[31];
    uint32_t result = deinit(table);

    llm_hci_command_handler_tab = 0;
    return result;
}
