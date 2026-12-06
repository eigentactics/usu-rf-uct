#include <stdint.h>
#include "phy/regs.h"

/* The original leaves a0 unchanged: return the incoming a0. */
uint32_t phy_enable_low_rate(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_c860 =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x60u);
    volatile uint32_t *const reg_c87c =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x7cu);

    *reg_c860 |= 0x400u;
    *reg_c860 |= 0x800u;
    *reg_c87c |= 0x800u;

    return incoming_a0;
}
