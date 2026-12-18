/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
	.text
	.globl ctl_direct0
ctl_direct0:            # plants a1 = 0 at a direct call
	addi sp,sp,-16
	sw ra,12(sp)
	li a1,0
	call ppTxPkt
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl ctl_join
ctl_join:               # a1=1 on one path, a1=0 on the other, joined
	addi sp,sp,-16
	sw ra,12(sp)
	li a1,1
	beqz a0,1f
	li a1,0
1:	call ppTxPkt
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl ctl_clobber
ctl_clobber:            # a1 set to 1 but clobbered by an intervening call
	addi sp,sp,-16
	sw ra,12(sp)
	li a1,1
	call something_else
	call ppTxPkt
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl ctl_rom_loop
ctl_rom_loop:           # ROM-style: table ptr loaded late, slot 172 loaded earlier in a loop; entry path has a1=0
	addi sp,sp,-16
	sw ra,12(sp)
	lui s2,0x3fce0
	li a1,0
	lw a2,-1704(s2)
	j 3f
2:	lw a4,172(a2)
	jalr a4
	li a1,1
	lw a2,-1704(s2)
3:	bnez a0,2b
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl ctl_rom_derived
ctl_rom_derived:        # table pointer derived (+128) and spilled; slot 172 via 44(base+128); a1=0
	addi sp,sp,-16
	sw ra,12(sp)
	lui a5,0x3fce0
	lw a5,-1704(a5)
	addi a5,a5,128
	sw a5,4(sp)
	call something_else
	lw a3,4(sp)
	lw a3,44(a3)
	li a1,0
	jalr a3
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.globl ctl_good
ctl_good:               # negative-of-control: li a1,1 then call
	li a1,1
	tail ppTxPkt
	.globl ctl_s1_clobber
ctl_s1_clobber:         # callee that clobbers s1 without saving
	li s1,0
	ret
