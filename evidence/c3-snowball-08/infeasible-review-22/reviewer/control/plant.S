/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
    .option nopic
    .section .text.plant_push39,"ax",@progbits
    .globl plant_push39
plant_push39:
    addi sp,sp,-208
    sw ra,204(sp)
    li a5,39
    sw a5,8(sp)
    li a5,13
    sw a5,12(sp)
    li a1,0
    addi a0,sp,8
    call esp_mesh_push_to_nwk_queue
    lw ra,204(sp)
    addi sp,sp,208
    ret
    .section .text.plant_io13,"ax",@progbits
    .globl plant_io13
plant_io13:
    addi sp,sp,-48
    sw ra,44(sp)
    li a5,13
    addi a0,sp,12
    sw a5,12(sp)
    call mesh_set_io_process
    lw ra,44(sp)
    addi sp,sp,48
    ret
    .section .text.plant_io9null,"ax",@progbits
    .globl plant_io9null
plant_io9null:
    addi sp,sp,-48
    sw ra,44(sp)
    li a5,9
    addi a0,sp,12
    sw a5,12(sp)
    sw zero,16(sp)
    call mesh_set_io_process
    lw ra,44(sp)
    addi sp,sp,48
    ret
    .section .text.plant_router_null,"ax",@progbits
    .globl plant_router_null
plant_router_null:
    addi sp,sp,-16
    sw ra,12(sp)
    li a0,0
    call mesh_set_router
    lw ra,12(sp)
    addi sp,sp,16
    ret
