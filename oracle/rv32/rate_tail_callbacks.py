# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Allocator callbacks for the final rate-table fixture."""

CALLBACK_BASE = 0x2F000
ALLOC_CONTROL = 0x400868
ALLOCATION = 0x402800


def stub_asm():
    return f"""
.section .rate_tail_callbacks,"ax",@progbits
.global rate_tail_zalloc
.type rate_tail_zalloc,@function
rate_tail_zalloc:
  li t0, {ALLOC_CONTROL:#x}
  lw t1, 0(t0)
  beqz t1, 1f
  li a0, {ALLOCATION:#x}
  ret
1:
  li a0, 0
  ret
.size rate_tail_zalloc,.-rate_tail_zalloc
.balign 64
.global rate_tail_free
.type rate_tail_free,@function
rate_tail_free:
  ret
.size rate_tail_free,.-rate_tail_free
"""
