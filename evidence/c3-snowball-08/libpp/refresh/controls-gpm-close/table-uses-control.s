# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
00000000 <ctl_store_through>:
   0:	000007b7          	lui	a5,0x0
			0: R_RISCV_HI20	ctl_tbl
   4:	0007a783          	lw	a5,0(a5) # 0
			4: R_RISCV_LO12_I	ctl_tbl
   8:	c398                	sw	a4,12(a5)
   a:	8082                	ret

00000000 <ctl_branch_escape>:
   0:	000007b7          	lui	a5,0x0
			0: R_RISCV_HI20	ctl_tbl
   4:	0007a783          	lw	a5,0(a5) # 0
			4: R_RISCV_LO12_I	ctl_tbl
   8:	c509                	beqz	a0,12 <.L2>
   a:	853e                	mv	a0,a5
   c:	4795                	li	a5,5
   e:	a011                	j	12 <.L2>
  10:	0001                	nop

00000012 <.L2>:
  12:	00000097          	auipc	ra,0x0
			12: R_RISCV_CALL	ctl_callee
  16:	000080e7          	jalr	ra # 12 <.L2>
  1a:	8082                	ret

00000000 <ctl_killed>:
   0:	000007b7          	lui	a5,0x0
			0: R_RISCV_HI20	ctl_tbl
   4:	0007a783          	lw	a5,0(a5) # 0
			4: R_RISCV_LO12_I	ctl_tbl
   8:	579c                	lw	a5,40(a5)
   a:	c398                	sw	a4,12(a5)
   c:	8782                	jr	a5
