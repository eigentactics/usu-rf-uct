#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_noise_floor(void)
{
    uint32_t value = *(volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x50u);
    return value | UINT32_C(0xfffffc00);
}
