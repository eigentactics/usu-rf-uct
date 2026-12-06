/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The original returns the address denoted by .LANCHOR1. That label
 * is local to rf_coexist.o, so a separately compiled replacement needs
 * the build to expose it at link time. The disassembly does not provide
 * the referenced data or its offset within the data section.
 */
extern unsigned char rf_coex_default_cfg[] __asm__("w59_rf_coexist_LANCHOR1");

void *bt_rf_coex_get_dft_cfg(void)
{
    return rf_coex_default_cfg;
}
