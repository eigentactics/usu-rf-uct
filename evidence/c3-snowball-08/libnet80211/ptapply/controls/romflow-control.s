# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Synthetic ROM-style listing (review 68): three store forms to g_ic+16 and one negative.

50000000 <mut_lw_form>:
50000000:	lui	a5,0x3fce0
50000004:	lw	a5,-1952(a5) # 3fcdf860 <g_ic_ptr>
50000008:	sw	a4,16(a5)
5000000a:	ret

50000010 <mut_addi_form>:
50000010:	lui	s0,0x3fce0
50000014:	addi	s0,s0,-1952 # 3fcdf860 <g_ic_ptr>
50000018:	lw	a5,0(s0)
5000001a:	sw	a4,16(a5)
5000001c:	ret

50000020 <mut_addi_then_zero>:
50000020:	lui	a5,0x3fce0
50000024:	lw	a5,-1952(a5) # 3fcdf860 <g_ic_ptr>
50000028:	addi	a5,a5,16
5000002a:	sw	a4,0(a5)
5000002c:	ret

50000030 <neg_other_global>:
50000030:	lui	a5,0x3fce0
50000034:	lw	a5,-128(a5)
50000038:	lui	a4,0x1
5000003a:	add	a5,a5,a4
5000003c:	lw	a5,-1952(a5)
5000003e:	sw	a4,16(a5)
50000040:	ret
