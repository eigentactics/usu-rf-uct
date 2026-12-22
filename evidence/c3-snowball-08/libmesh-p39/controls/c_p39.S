# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# p39flow.py planted controls. ctl_root has a 64-byte frame; its "type word" is sp+32 (watch 32:4) and it
# pushes sp+32 with ctl_push at the end. Each CASE plants one way a value can reach the word or a frame
# address can leave the model; CASE 0 is the clean baseline (only the constants 48 and 6 reach the push).
	.option nopic
	.option norelax
	.text
	.globl ctl_root
	.section .text.ctl_root,"ax",@progbits
ctl_root:
	addi	sp,sp,-64
	sw	ra,60(sp)
	li	a5,48
	sw	a5,32(sp)
	addi	a0,sp,32
	call	w_const			# stores 6 at +0
	addi	a0,sp,24
	call	w_chain			# passes a0+8 on to w_cond: reads only
.if CASE == 1
	addi	a0,sp,16
	call	w_over			# writes 39 at +16: sp+32
.endif
.if CASE == 2
	addi	a0,sp,0
	li	a1,10
	call	w_idx			# writes at +4*i: unknown offset
.endif
.if CASE == 3
	addi	a0,sp,8
	call	w_esc			# keeps the address in a global
.endif
.if CASE == 4
	addi	a0,sp,8
	lui	a5,%hi(g_fp)
	lw	a5,%lo(g_fp)(a5)
	jalr	a5			# function-pointer call
.endif
.if CASE == 5
	addi	a0,sp,40
	sw	a0,20(sp)		# the frame holds a frame address
	addi	a0,sp,20
	call	w_deref			# loads *a0 and stores 39 through it
.endif
.if CASE == 6
	li	a5,39
	sw	a5,32(sp)		# direct store, then not killed
.endif
.if CASE == 7
	li	a5,39
	sw	a5,32(sp)		# direct store, killed before the push
	li	a5,48
	sw	a5,32(sp)
.endif
.if CASE == 8
	addi	a0,sp,28
	call	w_chain2		# a0+4 -> w_put(+0, a1=39): 39 at sp+32 through two levels and an argument value
.endif
.if CASE == 9
	addi	a0,sp,32
	call	ext_unknown		# an external without a table entry
.endif
.if CASE == 10
	addi	a0,sp,32
	li	a1,39
	call	w_branch		# stores a1 at +0 on one branch only
.endif
.if CASE == 11
	addi	a0,sp,0
	call	w_count7		# counting loop i = 0..3 (bne 4): stores 39 at +7i+1, highest byte 22 < 32
.endif
.if CASE == 12
	addi	a0,sp,8
	call	w_count7		# the same from sp+8: highest byte sp+30 < 32
	addi	a0,sp,12
	call	w_count7		# from sp+12: +7*3+1 = sp+34 lands in the word (byte 34)
.endif
	addi	a0,sp,32
	call	ctl_push
	lw	ra,60(sp)
	addi	sp,sp,64
	ret

	.section .text.w_const,"ax",@progbits
	.globl w_const
w_const:
	li	a5,6
	sw	a5,0(a0)
	ret

	.section .text.w_chain,"ax",@progbits
	.globl w_chain
w_chain:
	addi	sp,sp,-16
	sw	ra,12(sp)
	addi	a0,a0,8
	call	w_cond
	lw	ra,12(sp)
	addi	sp,sp,16
	ret

	.section .text.w_cond,"ax",@progbits
	.globl w_cond
w_cond:
	lw	a5,0(a0)
	li	a0,0
	beqz	a5,1f
	li	a0,1
1:	ret

	.section .text.w_over,"ax",@progbits
	.globl w_over
w_over:
	li	a5,39
	sw	a5,16(a0)
	ret

	.section .text.w_idx,"ax",@progbits
	.globl w_idx
w_idx:
	li	a5,0
1:	slli	a4,a5,2
	add	a4,a4,a0
	sw	zero,0(a4)
	addi	a5,a5,1
	blt	a5,a1,1b
	ret

	.section .text.w_esc,"ax",@progbits
	.globl w_esc
w_esc:
	lui	a5,%hi(g_keep)
	sw	a0,%lo(g_keep)(a5)
	ret

	.section .text.w_deref,"ax",@progbits
	.globl w_deref
w_deref:
	lw	a5,0(a0)
	li	a4,39
	sw	a4,-8(a5)
	ret

	.section .text.w_chain2,"ax",@progbits
	.globl w_chain2
w_chain2:
	addi	sp,sp,-16
	sw	ra,12(sp)
	addi	a0,a0,4
	li	a1,39
	call	w_put
	lw	ra,12(sp)
	addi	sp,sp,16
	ret

	.section .text.w_put,"ax",@progbits
	.globl w_put
w_put:
	sw	a1,0(a0)
	ret

	.section .text.w_branch,"ax",@progbits
	.globl w_branch
w_branch:
	lw	a5,4(a0)
	beqz	a5,1f
	sw	a1,0(a0)
1:	ret

	.section .text.w_count7,"ax",@progbits
	.globl w_count7
w_count7:
	li	a5,0
	li	a3,7
	li	a2,4
1:	mul	a4,a5,a3
	add	a4,a4,a0
	li	a1,39
	sb	a1,1(a4)
	addi	a5,a5,1
	bne	a5,a2,1b
	ret

	.section .text.ctl_push,"ax",@progbits
	.globl ctl_push
ctl_push:
	lw	a0,0(a0)
	ret

	.section .bss.g_keep,"aw",@nobits
g_keep:	.zero 4
	.section .bss.g_fp,"aw",@nobits
g_fp:	.zero 4
