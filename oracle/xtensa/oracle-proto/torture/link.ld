/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
ENTRY(torture)
SECTIONS {
  . = 0x40380000; .text : { *(.literal .literal.* .text .text.*) }
  . = 0x3fc90000; .data : { *(.rodata .rodata.* .data .data.* .sdata .sdata.*) } .bss : { *(.bss .bss.* COMMON .sbss .sbss.*) }
  /DISCARD/ : { *(.comment) *(.xtensa.info) *(.xt.prop*) *(.xt.lit*) *(.eh_frame*) }
}
