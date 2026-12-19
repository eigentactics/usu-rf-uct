# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
	.option nopic
	.text
	.globl caller_passes_ptr
caller_passes_ptr:
	addi sp,sp,-16
	sw ra,12(sp)
	lui a0,%hi(SnifGlob)
	addi a0,a0,%lo(SnifGlob)
	call helper_store2
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl helper_store2
helper_store2:
	li a5,2
	sw a5,20(a0)
	ret
	.globl direct_lo12s_byte
direct_lo12s_byte:
	lui a4,%hi(SnifGlob+21)
	li a5,2
	sb a5,%lo(SnifGlob+21)(a4)
	ret
	.globl memset_cover
memset_cover:
	lui a0,%hi(SnifGlob+16)
	addi a0,a0,%lo(SnifGlob+16)
	li a1,2
	li a2,8
	tail memset
	.globl spill_reload
spill_reload:
	addi sp,sp,-16
	sw ra,12(sp)
	lui a5,%hi(SnifGlob)
	addi a5,a5,%lo(SnifGlob)
	sw a5,4(sp)
	call esp_wifi_get_mode
	lw a5,4(sp)
	li a4,2
	sh a4,22(a5)
	lw ra,12(sp)
	addi sp,sp,16
	ret
