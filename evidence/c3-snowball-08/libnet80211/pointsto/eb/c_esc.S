# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# eb-lane escape control: an eb handed to code outside the model may come back through any untracked
# load, so a later store at +4 through such a pointer must be reported.
	.text
	.globl esf_buf_alloc_dynamic
	.type esf_buf_alloc_dynamic,@function
esf_buf_alloc_dynamic:
	addi sp,sp,-16
	sw ra,12(sp)
	lui a5,%hi(g_osi_funcs_p)
	lw a5,%lo(g_osi_funcs_p)(a5)
	lw a5,360(a5)
	jalr a5
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.size esf_buf_alloc_dynamic, .-esf_buf_alloc_dynamic
	.globl c_escape
	.type c_escape,@function
c_escape:
	addi sp,sp,-16
	sw ra,12(sp)
	sw s0,8(sp)
	mv s0,a1
	call esf_buf_alloc_dynamic
	call ext_sink                # the eb escapes
	lw a5,0(s0)                  # an untracked load: may return the eb
	sw zero,4(a5)                # POSITIVE eb+4 (unknown offset in the header)
	lw s0,8(sp)
	lw ra,12(sp)
	addi sp,sp,16
	ret
	.size c_escape, .-c_escape
