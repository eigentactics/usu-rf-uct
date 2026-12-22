# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Synthetic mutation input (review 68): a cipher-like descriptor whose +0x10 word reaches bar_encap only as .text+4.
    .text
    .type foo_encap, @function
foo_encap:
    nop
    nop
    .type bar_encap, @function
bar_encap:
    li a0,1
    ret
    .size bar_encap, .-bar_encap
    .data
    .globl fake_cipher
fake_cipher:
    .word 0,0,0,0
    .word .text+4      # section symbol + addend -> bar_encap (no named reloc)
    .word 0
