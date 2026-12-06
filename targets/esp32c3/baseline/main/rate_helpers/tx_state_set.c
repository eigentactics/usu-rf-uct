#include <stdint.h>
#include "phy/regs.h"

uint32_t tx_state_set(uint32_t state)
{
    volatile uint32_t *const reg_b0 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb0u);
    volatile uint32_t *const reg_b4 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb4u);
    volatile uint32_t *const reg_b8 = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb8u);
    volatile uint32_t *const reg_bc = (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xbcu);
    const uint32_t mask = 0x3f3f3f3fu;
    const uint32_t bits = state & 3u;

    *reg_b0 = (*reg_b0 & mask) | 0x00404000u;
    *reg_b4 = (*reg_b4 & mask) | (bits << 30);

    const uint32_t result = (*reg_b8 & mask) | (bits << 6);
    *reg_b8 = result;
    *reg_bc = *reg_bc & 0xffffff3fu;

    return result;
}
