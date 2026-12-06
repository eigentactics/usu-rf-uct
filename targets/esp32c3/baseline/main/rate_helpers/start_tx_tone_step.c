/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t start_tx_tone_step(uint32_t a0, uint32_t a1, uint32_t a2,
                            uint32_t a3, uint32_t a4, uint32_t a5)
{
    const uint32_t keep = 0xf0000000u;
    const uint32_t field = 0x0fffffffu;
    uint32_t split = MMIO32((DR_REG_FE_BASE + 0x40u)) & (1u << 29);
    uint32_t reg = MMIO32(DR_REG_FE_BASE);

    if ((a0 | a3) != 0u) {
        MMIO32(DR_REG_FE_BASE) = reg & ~(1u << 26);
        reg = MMIO32((DR_REG_FE_BASE + 0x1e4u)) | (1u << 10);
    } else {
        MMIO32(DR_REG_FE_BASE) = reg | (1u << 26);
        reg = MMIO32((DR_REG_FE_BASE + 0x1e4u)) & ~(1u << 10);
    }
    MMIO32((DR_REG_FE_BASE + 0x1e4u)) = reg;

    if (split != 0u) {
        reg = MMIO32((DR_REG_FE_BASE + 0x50u));
        MMIO32((DR_REG_FE_BASE + 0x50u)) = (reg & ~3u) | (a1 & 3u);
        reg = MMIO32((DR_REG_FE_BASE + 0x50u));
        MMIO32((DR_REG_FE_BASE + 0x50u)) = (reg & ~12u) | ((a4 << 2) & 12u);

        /* The field mask discards the sign-fill bits of each RV32 SRAI. */
        a1 >>= 2;
        a4 >>= 2;
    }

    reg = MMIO32((DR_REG_FE_BASE + 0x40u));
    MMIO32((DR_REG_FE_BASE + 0x40u)) =
        (reg & keep) | ((a1 | (a0 << 18) | (((0u - a2) & 0xffu) << 10)) & field);
    reg = MMIO32((DR_REG_FE_BASE + 0x44u));
    MMIO32((DR_REG_FE_BASE + 0x44u)) =
        (reg & keep) | ((a4 | (a3 << 18) | (((0u - a5) & 0xffu) << 10)) & field);

    return keep;
}
