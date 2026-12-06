/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t llm_hci_command_handler_tab;

uint32_t r_llm_hci_cmd_handler_tab_p_get(void)
{
    return llm_hci_command_handler_tab;
}
