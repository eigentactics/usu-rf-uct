# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
	.section .text.pm_save_tbtt_info_planted,"ax",@progbits
	.globl pm_save_tbtt_info_planted
	.type pm_save_tbtt_info_planted,@function
pm_save_tbtt_info_planted:
	addi sp,sp,-16
	sw ra,12(sp)
	sw s0,8(sp)
	mv s0,a0
	sb zero,14(s0)
	call pm_stop
	lui a5,%hi(g_pm)
	addi a5,a5,%lo(g_pm)
	sw zero,12(a5)
	lw a5,0(a5)
	jalr a5
	lw ra,12(sp)
	lw s0,8(sp)
	addi sp,sp,16
	ret
