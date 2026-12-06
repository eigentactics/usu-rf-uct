/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * .LANCHOR1 is an object-local relocation target in llc_llcp.o.
 * The link must make that exact address visible to this translation unit
 * as .LANCHOR1; the original object-local symbol cannot resolve a
 * reference from a separate object.
 */
extern const unsigned char llcp_table_anchor[] __asm__("w59_llc_llcp_LANCHOR1");

const void *r_llcp_pdu_handler_tab_p_get(void)
{
    return llcp_table_anchor;
}
