/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ll_connection_update_ind_handler_hack(void);
extern void ll_channel_map_ind_handler_hack(void);
extern void ll_phy_update_ind_handler_hack(void);

/*
 * This symbol must resolve to the table base at llc_llcp.o's .LANCHOR1.
 * If that label is object-local, expose an alias at the same address and
 * define LLCP_TABLE_SYMBOL to the alias name when compiling this file.
 */
#ifndef LLCP_TABLE_SYMBOL
#define LLCP_TABLE_SYMBOL "w59_llc_llcp_LANCHOR1"
#endif
extern const unsigned char llcp_table_base[] __asm__(LLCP_TABLE_SYMBOL);

typedef uint32_t llcp_word_t __attribute__((__may_alias__));

/* The returned handler address is a single RV32 ABI word in a0. */
uintptr_t r_llc_llcp_pdu_handler_get_overwrite(uint32_t opcode)
{
    switch (opcode) {
    case 0:
        return (uintptr_t)&ll_connection_update_ind_handler_hack;
    case 1:
        return (uintptr_t)&ll_channel_map_ind_handler_hack;
    case 24:
        return (uintptr_t)&ll_phy_update_ind_handler_hack;
    default: {
        uint32_t offset = opcode * UINT32_C(12);
        uintptr_t address = (uintptr_t)llcp_table_base + offset;
        return *(const llcp_word_t *)address;
    }
    }
}
