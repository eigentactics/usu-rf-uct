/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void r_assert_param(int, int, const char *, int);

/*
 * The disassembly identifies .LC0 but does not include its contents.
 * The build must expose the original constant as a linkable .LC0 symbol.
 */
extern const char ll_connection_update_ind_assert_text[] __asm__("w59_llc_con_upd_LC0");

int ll_connection_update_ind_handler(void)
{
    r_assert_param(0, 0, ll_connection_update_ind_assert_text, 1279);
    return 0;
}
