# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
    .section .text.esp_wifi_planted_set_ps_now,"ax",@progbits
    .globl esp_wifi_planted_set_ps_now
    .type esp_wifi_planted_set_ps_now,@function
esp_wifi_planted_set_ps_now:
    addi sp,sp,-16
    sw ra,12(sp)
    li a0,4
    call pm_offchan_execute_ready_cb
    lw ra,12(sp)
    addi sp,sp,16
    ret
