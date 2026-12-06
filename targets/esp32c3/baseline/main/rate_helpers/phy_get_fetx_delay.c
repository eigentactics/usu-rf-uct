#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_fetx_delay(void)
{
    uint32_t control = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x70u);
    uint32_t delay = *(volatile uint32_t *)(uintptr_t)FE_GEN_CTRL;

    return (control & 0x40000000u) ? 0u : (delay & 0x1ffu);
}
