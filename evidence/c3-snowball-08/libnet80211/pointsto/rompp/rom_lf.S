# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# pt-rompp controls: a synthetic stand-in for the mask-ROM ELF (linked by controls-rompp.sh at ROM addresses). Every
# store goes to 0x3fce0000 - 1688 = p_set (rom_lf.ld) through a lui base; the question is whether --rom-lui-flow
# names it. Written for the controls; not derived from any retail body.
        .section .text,"ax",@progbits
        .globl rom_helper
        .type rom_helper,@function
rom_helper:
        ret
        .size rom_helper, .-rom_helper
# positive: a callee-saved base survives a call
        .globl rom_lf_call
        .type rom_lf_call,@function
rom_lf_call:
        addi sp,sp,-16
        sw ra,12(sp)
        sw s1,8(sp)
        lui s1,0x3fce0
        jal ra,rom_helper
        sw a0,-1688(s1)
        lw s1,8(sp)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size rom_lf_call, .-rom_lf_call
# positive: both paths into the label carry the same base
        .globl rom_lf_join
        .type rom_lf_join,@function
rom_lf_join:
        lui a5,0x3fce0
        beqz a0,1f
        addi a1,a1,1
1:      sw a1,-1688(a5)
        ret
        .size rom_lf_join, .-rom_lf_join
# negative: the paths disagree (0x3fce0000 vs 0x3fcd0000)
        .globl rom_lf_disagree
        .type rom_lf_disagree,@function
rom_lf_disagree:
        beqz a0,1f
        lui a5,0x3fce0
        j 2f
1:      lui a5,0x3fcd0
2:      sw a1,-1688(a5)
        ret
        .size rom_lf_disagree, .-rom_lf_disagree
# negative: a caller-saved base does not survive a call
        .globl rom_lf_clob
        .type rom_lf_clob,@function
rom_lf_clob:
        addi sp,sp,-16
        sw ra,12(sp)
        lui a5,0x3fce0
        jal ra,rom_helper
        sw a1,-1688(a5)
        lw ra,12(sp)
        addi sp,sp,16
        ret
        .size rom_lf_clob, .-rom_lf_clob
# negative: the store is entered from outside the body (rom_lf_jumper), where s1 is anything
        .globl rom_lf_mid
        .type rom_lf_mid,@function
rom_lf_mid:
        lui s1,0x3fce0
        .globl rom_lf_mid_l
rom_lf_mid_l:
        sw a1,-1688(s1)
        ret
        .size rom_lf_mid, .-rom_lf_mid
        .globl rom_lf_jumper
        .type rom_lf_jumper,@function
rom_lf_jumper:
        mv s1,a0
        j rom_lf_mid_l
        .size rom_lf_jumper, .-rom_lf_jumper
# negative: a ROM data word (rodata below) points at the store, an entry the flow cannot see
        .globl rom_lf_dw
        .type rom_lf_dw,@function
rom_lf_dw:
        lui s1,0x3fce0
        .globl rom_lf_dw_l
rom_lf_dw_l:
        sw a1,-1688(s1)
        ret
        .size rom_lf_dw, .-rom_lf_dw
        .section .rodata,"a",@progbits
        .word rom_lf_dw_l
# review 90: negative, the data word lies in a non-ALLOC section (cf. the real ROM ELF .rodata.interface, .data_*_rom)
        .section .text,"ax",@progbits
        .globl rom_lf_dwn
        .type rom_lf_dwn,@function
rom_lf_dwn:
        lui s1,0x3fce0
        .globl rom_lf_dwn_l
rom_lf_dwn_l:
        sw a1,-1688(s1)
        ret
        .size rom_lf_dwn, .-rom_lf_dwn
        .section .iface_tbl,"",@progbits
        .word rom_lf_dwn_l
