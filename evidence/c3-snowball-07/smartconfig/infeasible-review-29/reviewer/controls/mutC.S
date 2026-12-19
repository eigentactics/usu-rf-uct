# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Review 29 control (hand-written idioms; no retail bytes).
	.text
	.globl mut_addi_idiom
mut_addi_idiom:
	lui a5,%hi(g_wifi_nvs)
	lw a5,%lo(g_wifi_nvs)(a5)
	addi a5,a5,1476
	sw a0,4(a5)
	ret
	.globl mut_getter_byte
mut_getter_byte:
	addi sp,sp,-16
	sw ra,12(sp)
	call wifi_nvs_get
	sw a0,0(sp)
	lw a4,0(sp)
	li a5,3
	sb a5,1483(a4)
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl mut_memset
mut_memset:
	lui a0,%hi(g_wifi_nvs)
	lw a0,%lo(g_wifi_nvs)(a0)
	addi a0,a0,1400
	li a1,3
	li a2,100
	tail memset
	.globl mut_lui_neg
mut_lui_neg:
	lui a5,%hi(g_wifi_nvs)
	lw a5,%lo(g_wifi_nvs)(a5)
	li a4,1481
	add a5,a5,a4
	li a3,3
	sb a3,0(a5)
	ret
	.globl mut_nvs_set62
mut_nvs_set62:
	li a0,62
	li a1,3
	li a2,1
	tail wifi_nvs_set
	.globl mut_direct_sym
mut_direct_sym:
	lui a5,%hi(s_wifi_nvs+1480)
	li a4,3
	sw a4,%lo(s_wifi_nvs+1480)(a5)
	ret
	.globl neg_neighbour
neg_neighbour:
	lui a5,%hi(g_wifi_nvs)
	lw a5,%lo(g_wifi_nvs)(a5)
	sw a0,1476(a5)
	sb a0,1484(a5)
	ret
