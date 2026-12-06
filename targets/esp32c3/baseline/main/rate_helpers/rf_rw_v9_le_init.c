/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#define MMIO32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define RF32(offset)    MMIO32(0x60031000u + (offset))

static __attribute__((used, noinline))
uint32_t rf_rw_v9_le_init_impl(uint32_t incoming_a0)
{
    MMIO32(0x60011050u) = (MMIO32(0x60011050u) & 0xfffff800u) | 0x2d0u;
    RF32(0x074u) = RF32(0x074u) & 0xffffdfffu;

    RF32(0x080u) = (RF32(0x080u) & 0xffffff00u) | 0x00000064u;
    RF32(0x080u) = (RF32(0x080u) & 0xff00ffffu) | 0x00640000u;
    RF32(0x080u) = (RF32(0x080u) & 0x00ffffffu) | 0x0a000000u;
    RF32(0x084u) = (RF32(0x084u) & 0xffffff00u) | 0x00000064u;
    RF32(0x084u) = (RF32(0x084u) & 0xff00ffffu) | 0x00640000u;
    RF32(0x088u) = (RF32(0x088u) & 0xffffff00u) | 0x00000064u;
    RF32(0x088u) = (RF32(0x088u) & 0xff00ffffu) | 0x00640000u;
    RF32(0x08cu) = (RF32(0x08cu) & 0xffffff00u) | 0x00000064u;
    RF32(0x08cu) = (RF32(0x08cu) & 0xff00ffffu) | 0x00640000u;

    RF32(0x000u) = RF32(0x000u) | 0x0000000fu;
    RF32(0x000u) = RF32(0x000u) | 0x00004000u;
    RF32(0x0e0u) = (RF32(0x0e0u) & 0xfc00ffffu) | 0x01900000u;
    RF32(0x0e0u) = (RF32(0x0e0u) & 0xfffffe00u) | 0x000000fau;
    RF32(0x070u) = 0;
    RF32(0x074u) = RF32(0x074u) | 0x00001020u;
    RF32(0x078u) = 0xc8c00100u;
    RF32(0x078u) = (RF32(0x078u) & 0xfff8ffffu) | 0x00010000u;

    RF32(0x090u) = 0x00020202u;
    RF32(0x094u) = 0x00020202u;
    RF32(0x098u) = 0x0f020202u;
    RF32(0x09cu) = 0x0f020202u;
    RF32(0x098u) = (RF32(0x098u) & 0xff00ffffu) | 0x00320000u;
    RF32(0x09cu) = (RF32(0x09cu) & 0xff00ffffu) | 0x00320000u;

    RF32(0x2c4u) = RF32(0x2c4u) | 1u;
    RF32(0x204u) = (RF32(0x204u) & 0xfffc0000u) | 0x00034000u;
    RF32(0x204u) = RF32(0x204u) & 0x0003ffffu;
    RF32(0x208u) = RF32(0x208u) | 0xfffc0000u;

    return incoming_a0;
}

/* The original leaves a0 untouched, so forward its entry value to the helper. */
__attribute__((naked))
uint32_t rf_rw_v9_le_init(void)
{
    __asm__("tail rf_rw_v9_le_init_impl");
}
