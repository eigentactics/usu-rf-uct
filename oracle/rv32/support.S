/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
 */
# Shared libc helpers are weak: several wave callback stubs link their own copies,
# and the copy present when a receipt was graded must keep winning on replay.
/* Additional firmware stubs for the rv32-capacity isolated verifier. */
.section .text.memcmp,"ax",@progbits
.weak memcmp
.type memcmp, @function
memcmp:
1:
    beqz a2, 3f
    lbu t0, 0(a0)
    lbu t1, 0(a1)
    bne t0, t1, 2f
    addi a0, a0, 1
    addi a1, a1, 1
    addi a2, a2, -1
    j 1b
2:
    sub a0, t0, t1
    ret
3:
    li a0, 0
    ret
.size memcmp, .-memcmp

.section .text.strcpy,"ax",@progbits
.weak strcpy
.type strcpy, @function
strcpy:
    mv t0, a0
1:
    lbu t1, 0(a1)
    sb t1, 0(t0)
    beqz t1, 2f
    addi t0, t0, 1
    addi a1, a1, 1
    j 1b
2:
    ret
.size strcpy, .-strcpy

.section .text.memset,"ax",@progbits
.weak memset
.type memset, @function
memset:
    mv t0, a0
    beqz a2, 4f
    andi a1, a1, 0xff
    slli t1, a1, 8
    or a1, a1, t1
    slli t1, a1, 16
    or a1, a1, t1
1:
    andi t1, t0, 3
    beqz t1, 2f
    sb a1, 0(t0)
    addi t0, t0, 1
    addi a2, a2, -1
    bnez a2, 1b
    j 4f
2:
    li t1, 4
    bltu a2, t1, 3f
    sw a1, 0(t0)
    addi t0, t0, 4
    addi a2, a2, -4
    j 2b
3:
    beqz a2, 4f
    sb a1, 0(t0)
    addi t0, t0, 1
    addi a2, a2, -1
    j 3b
4:
    ret
.size memset, .-memset

.section .text.chm_get_band_from_chan,"ax",@progbits
.weak chm_get_band_from_chan
.type chm_get_band_from_chan, @function
chm_get_band_from_chan:
    li t0, 14
    bgtu a0, t0, 1f
    li a0, 1
    ret
1:
    li a0, 2
    ret
.size chm_get_band_from_chan, .-chm_get_band_from_chan

/* Controlled regulatory callbacks for regdomain_tail. */
.macro reg_tail_stub name, offset
.section .text.\name,"ax",@progbits
.weak \name
.type \name, @function
\name:
    li t0, 0x400870 + \offset
    lw a0, 0(t0)
    ret
.size \name, .-\name
.endm
reg_tail_stub chm_check_channel_is_valid, 0
reg_tail_stub ieee80211_regdomain_min_chan, 4
reg_tail_stub ieee80211_regdomain_max_chan, 8
reg_tail_stub ieee80211_regdomain_ap_min_chan, 12
reg_tail_stub ieee80211_regdomain_ap_max_chan, 16
reg_tail_stub ieee80211_regdomain_chan_in_range, 20

.section .text.wifi_log,"ax",@progbits
.weak wifi_log
.type wifi_log, @function
wifi_log:
    ret
.size wifi_log, .-wifi_log

.section .text.ic_set_sta,"ax",@progbits
.weak ic_set_sta
.type ic_set_sta, @function
ic_set_sta:
    ret
.size ic_set_sta, .-ic_set_sta

.section .text.__ctzsi2,"ax",@progbits
.weak __ctzsi2
.type __ctzsi2, @function
__ctzsi2:
    li t0, 0
1:
    andi t1, a0, 1
    bnez t1, 2f
    srli a0, a0, 1
    addi t0, t0, 1
    j 1b
2:
    mv a0, t0
    ret
.size __ctzsi2, .-__ctzsi2

.section .text.strncmp,"ax",@progbits
.weak strncmp
.type strncmp, @function
strncmp:
1:
    beqz a2, 3f
    lbu t0, 0(a0)
    lbu t1, 0(a1)
    bne t0, t1, 2f
    beqz t0, 3f
    addi a0, a0, 1
    addi a1, a1, 1
    addi a2, a2, -1
    j 1b
2:
    sub a0, t0, t1
    ret
3:
    li a0, 0
    ret
.size strncmp, .-strncmp

.section .text.strlen,"ax",@progbits
.weak strlen
.type strlen, @function
strlen:
    mv t0, a0
1:
    lbu t1, 0(t0)
    beqz t1, 2f
    addi t0, t0, 1
    j 1b
2:
    sub a0, t0, a0
    ret
.size strlen, .-strlen

.section .text.strnlen,"ax",@progbits
.weak strnlen
.type strnlen, @function
strnlen:
    mv t0, a0
    add t2, a0, a1
1:
    beq t0, t2, 2f
    lbu t1, 0(t0)
    beqz t1, 2f
    addi t0, t0, 1
    j 1b
2:
    sub a0, t0, a0
    ret
.size strnlen, .-strnlen

.section .text.memmove,"ax",@progbits
.weak memmove
.type memmove, @function
memmove:
    beqz a2, 4f
    mv t0, a0
    mv t1, a1
    bltu t0, t1, 1f
    add t0, t0, a2
    add t1, t1, a2
2:
    addi t0, t0, -1
    addi t1, t1, -1
    lbu t2, 0(t1)
    sb t2, 0(t0)
    addi a2, a2, -1
    bnez a2, 2b
    ret
1:
    lbu t2, 0(t1)
    sb t2, 0(t0)
    addi t0, t0, 1
    addi t1, t1, 1
    addi a2, a2, -1
    bnez a2, 1b
4:
    ret
.size memmove, .-memmove
