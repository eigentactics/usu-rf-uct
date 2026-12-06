/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint8_t ll_channel_map_ind_handler_hack[];
extern uint8_t ll_phy_update_ind_handler_hack[];
extern uint8_t ll_connection_update_ind_handler_hack[];

typedef uint32_t (*llcp_table_getter_t)(uint32_t);
typedef uint32_t llcp_word_t __attribute__((__may_alias__));

uint32_t r_llc_llcp_pdu_handler_get_overwrite(uint32_t opcode)
{
    llcp_table_getter_t get_table =
        (llcp_table_getter_t)(uintptr_t)r_ip_funcs_p[369];
    uint32_t base = get_table(opcode);

    switch (opcode) {
    case 0:
        return (uint32_t)(uintptr_t)ll_connection_update_ind_handler_hack;
    case 1:
        return (uint32_t)(uintptr_t)ll_channel_map_ind_handler_hack;
    case 24:
        return (uint32_t)(uintptr_t)ll_phy_update_ind_handler_hack;
    default:
        return *(const llcp_word_t *)(uintptr_t)(base + 12u * opcode);
    }
}
