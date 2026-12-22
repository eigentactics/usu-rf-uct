# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-recheck control for fieldflow.py (flash only): a store to s_obj+8 whose offset lives only in the relocation
# addend (objdump shows `sw a0,0(a5)` with R_RISCV_LO12_S s_obj+0x8).
        .section .text.f_ctl,"ax",@progbits
        .globl f_ctl
        .type f_ctl,@function
f_ctl:
        lui a5,%hi(s_obj+8)
        sw a0,%lo(s_obj+8)(a5)
        ret
        .size f_ctl, .-f_ctl
        .section .bss.s_obj,"aw",@nobits
        .globl s_obj
s_obj:  .zero 16
