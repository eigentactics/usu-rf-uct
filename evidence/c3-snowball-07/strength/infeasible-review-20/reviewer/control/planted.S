# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
    .section .text.planted_caller,"ax",@progbits
    .globl planted_caller
planted_caller:
    addi sp,sp,-16
    sw ra,12(sp)
    li a2,0
    call pm_coex_update_wifi_time_slice_state
    lw ra,12(sp)
    addi sp,sp,16
    ret
    .section .data.planted_slot,"aw",@progbits
    .globl planted_slot
planted_slot:
    .word pm_coex_recalculate_wifi_time_slice
    .section .text.planted_lea,"ax",@progbits
planted_lea:
    lui a0,%hi(pm_coex_recalculate_wifi_time_slice)
    addi a0,a0,%lo(pm_coex_recalculate_wifi_time_slice)
    ret
