# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# eb-lane controls for ptsto.py (--alloc *@FN, --layout, --static-obj). Assemble as esf_buf.o so the
# --static-obj member suffix matches. See controls-eb.sh for the expected WRITE sets.
	.text
	.globl esf_buf_alloc_dynamic
	.type esf_buf_alloc_dynamic,@function
esf_buf_alloc_dynamic:              # born: ebd (size not constant)
	addi sp,sp,-16
	sw ra,12(sp)
	addi a0,a1,100
	lui a5,%hi(g_osi_funcs_p)
	lw a5,%lo(g_osi_funcs_p)(a5)
	lw a5,360(a5)
	jalr a5
	addi a4,a0,48
	sw a4,4(a0)                  # POSITIVE eb+4 (header field, known offset)
	addi a4,a0,60
	sw a4,44(a0)                 # eb+44 = desc (interior pointer)
	addi a4,a0,96
	sw a4,16(a0)                 # eb+16 = buffer
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.size esf_buf_alloc_dynamic, .-esf_buf_alloc_dynamic

	.globl c_interior
	.type c_interior,@function
c_interior:                          # a0 = an eb from the allocator
	addi sp,sp,-16
	sw ra,12(sp)
	call esf_buf_alloc_dynamic
	lw a5,44(a0)                 # desc
	li a4,15
	sw a4,4(a5)                  # POSITIVE desc+4 = ebd+64, through the loaded interior pointer
	addi a3,a0,60
	sw a4,16(a3)                 # POSITIVE desc+16 = ebd+76, through computed interior pointer
	lw a2,16(a0)                 # buffer pointer
	lw a1,8(sp)                  # a scalar the model does not know
	add a2,a2,a1                 # unknown amount: stays in the buffer (A-SUB)
	sw a4,4(a2)                  # NEGATIVE for eb+4: a buffer write
	lw a1,44(a0)
	mv a0,a1
	li a2,36
	call memcpy                  # POSITIVE desc block write (covers ebd+64, +76), NEGATIVE for eb+4
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.size c_interior, .-c_interior

	.globl c_static
	.type c_static,@function
c_static:                            # static type-5 objects
	lui a5,%hi(eb_space)
	addi a5,a5,%lo(eb_space)
	addi a5,a5,48                # the second element: still offset 0 of an eb5
	sw zero,4(a5)                # POSITIVE eb5+4
	lui a4,%hi(eb_txdesc_space)
	addi a4,a4,%lo(eb_txdesc_space)
	sw a4,44(a5)
	sw zero,40(a5)               # NEGATIVE eb5+4
	ret
	.size c_static, .-c_static

	.bss
	.globl eb_space
eb_space: .space 192
	.globl eb_txdesc_space
eb_txdesc_space: .space 144
