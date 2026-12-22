# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-ppbases controls: a minimal stand-in for the mask-ROM ELF (linked by controls-ppbases.sh at ROM addresses).
# _bss_start.._bss_end is the reset code's clear table (start, end, 0): it zeroes 0x3fcdf900..0x3fcdf970, which holds
# p_set (0x3fcdf968) and p_zero (0x3fcdf96c) but not p_nz (0x3fcdf980). p_ro (0x3ff1ee40, read-only data) holds &rom_obj (0x3fcdf800).
        .section .text,"ax",@progbits
        .globl rom_set
        .type rom_set,@function
rom_set:                        # *(p_set) = a0, through an absolute lui + negative immediate (0x3fce0000 - 1688)
        lui a5,0x3fce0
        sw a0,-1688(a5)
        ret
        .size rom_set, .-rom_set
        .globl __ctzsi2
        .type __ctzsi2,@function
__ctzsi2:
        neg a5,a0
        and a0,a5,a0
        ret
        .size __ctzsi2, .-__ctzsi2
        .p2align 2
        .globl _bss_start
_bss_start:
        .word 0x3fcdf900, 0x3fcdf970, 0
        .globl _bss_end
_bss_end:
        .section .rodata,"a",@progbits
        .word 0x3fcdf800, 0
