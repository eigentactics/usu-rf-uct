# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Synthetic ROM-style listing (romjr, 2026-12-22): jr forms for romflow.py, run without a ROM ELF.

50000100 <pos_tail_slot>:
50000100:	lui	a5,0x3fce0
50000104:	lw	a0,-1952(a5)
50000108:	lui	a4,0x3fce0
5000010c:	lw	a4,-1708(a4)
50000110:	lw	t1,228(a4)
50000114:	jr	t1

50000120 <pos_switch_case>:
50000120:	lui	a5,0x3fce0
50000124:	lw	a5,-1952(a5)
50000128:	lui	s3,0x3ff1b
5000012c:	addi	s3,s3,1428
50000130:	slli	a4,a0,0x2
50000134:	add	a4,a4,s3
50000138:	lw	a4,0(a4)
5000013c:	jr	a4
50000140:	ret
50000142:	sw	a6,16(a5)
50000146:	ret

50000150 <neg_tail_no_gic>:
50000150:	lui	a5,0x3fce0
50000154:	lw	a5,-1952(a5)
50000158:	li	a5,0
5000015a:	lui	a4,0x3fce0
5000015e:	lw	a4,-1708(a4)
50000162:	lw	t1,228(a4)
50000166:	jr	t1
