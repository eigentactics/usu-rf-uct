#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_rx11blr_cfg(uint32_t enable)
{
    volatile uint32_t *const reg_c860 =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x60u);
    volatile uint32_t *const reg_c87c =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x7cu);
    const uint32_t bit = enable & 1u;
    const uint32_t bit11 = bit << 11;
    uint32_t value;

    value = *reg_c860;
    *reg_c860 = (value & ~0x400u) | (bit << 10);

    value = *reg_c860;
    *reg_c860 = (value & ~0x800u) | bit11;

    value = *reg_c87c;
    value = (value & ~0x800u) | bit11;
    *reg_c87c = value;

    return value;
}
