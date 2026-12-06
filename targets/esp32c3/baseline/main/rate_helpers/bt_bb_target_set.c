/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void bt_bb_target_set(void);

/*
 * The public prototype has no parameters, but the original code consumes
 * the incoming a0. A tail entry passes that register to C as an argument
 * before any compiler-generated code can overwrite it.
 */
__asm__(
    ".pushsection .text.bt_bb_target_set,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl bt_bb_target_set\n"
    ".type bt_bb_target_set, @function\n"
    "bt_bb_target_set:\n"
    "tail bt_bb_target_set_impl\n"
    ".size bt_bb_target_set, .-bt_bb_target_set\n"
    ".popsection\n"
);

static inline uint32_t
mmio_update(uintptr_t address, uint32_t keep_mask, uint32_t bits)
{
    volatile uint32_t *const reg = (volatile uint32_t *)address;
    uint32_t value = (*reg & keep_mask) | bits;
    *reg = value;
    return value;
}

static uint32_t bt_bb_target_set_impl(uint32_t incoming_a0)
    __asm__("bt_bb_target_set_impl") __attribute__((used, noinline));

static uint32_t bt_bb_target_set_impl(uint32_t incoming_a0)
{
    const uint32_t target = 0u - incoming_a0;
    const uint32_t low9 = target & 0x1ffu;
    const uint32_t bits9 = (target << 9) & 0x0003fe00u;
    const uint32_t bits14 = (target << 14) & 0x007fc000u;
    const uint32_t bits23 = target << 23;

    mmio_update(0x6001c080u, 0xfffe00ffu, (target << 8) & 0x0001ff00u);
    mmio_update(0x60011898u, 0xfffffe00u, low9);
    mmio_update(0x6001c144u, 0xfffffe00u, low9);
    mmio_update(0x6001189cu, 0xfffffe00u, low9);
    mmio_update(0x6001c0d0u, 0xfffffe00u, low9);
    mmio_update(0x60011840u, 0xffc01fffu, (target << 13) & 0x003fe000u);
    mmio_update(0x6001c144u, 0xfffc01ffu, bits9);
    mmio_update(0x6001189cu, 0xfffc01ffu, bits9);
    mmio_update(0x600118b0u, 0x007fffffu, bits23);
    mmio_update(0x600118b0u, 0xff803fffu, bits14);
    mmio_update(0x6001c080u, 0xff81ffffu, 0x00180000u);
    mmio_update(0x60011898u, 0xffff81ffu, 0x00001800u);
    mmio_update(0x6001c144u, 0xff03ffffu, 0x00300000u);
    mmio_update(0x6001189cu, 0xff03ffffu, 0x00300000u);
    mmio_update(0x6001c1a4u, 0xfffffe00u, low9);
    const uint32_t final_a0 = mmio_update(0x60011894u, 0xff803fffu, bits14);
    mmio_update(0x6001c1a4u, 0xfffc01ffu, bits9);
    mmio_update(0x60011894u, 0x007fffffu, bits23);

    /* Preserve the original exit value in a0 despite the public void type. */
    return final_a0;
}
