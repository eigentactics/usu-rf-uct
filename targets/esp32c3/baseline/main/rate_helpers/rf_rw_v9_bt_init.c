/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t mac_write(uint32_t address, uint32_t value);

static inline void update_reg(uint32_t offset, uint32_t mask, uint32_t bits)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(0x60031000u + offset);
    uint32_t value = *reg;
    *reg = (value & mask) | bits;
}

uint32_t rf_rw_v9_bt_init(void)
{
    mac_write(0x60031070u, 0u);
    update_reg(0x074u, 0xffffffffu, 0x00001020u);

    mac_write(0x60031478u, 0x04070100u);
    mac_write(0x60031490u, 0x00000202u);
    update_reg(0x490u, 0xffff80ffu, 0x00000500u);

    uint32_t result = mac_write(0x6003147cu, 0x39003900u);

    update_reg(0x48cu, 0xff00ffffu, 0x00820000u);
    update_reg(0x48cu, 0xffffff00u, 0x00000082u);
    update_reg(0x474u, 0xffbfffffu, 0u);
    update_reg(0x428u, 0xffffffc0u, 0x0000001eu);
    update_reg(0x400u, 0xffffffffu, 0x00001000u);
    update_reg(0x400u, 0xffffffffu, 0x00010000u);
    update_reg(0x4e0u, 0xfc00ffffu, 0x01be0000u);
    update_reg(0x4e0u, 0xfffffe00u, 0x0000012cu);

    return result;
}
