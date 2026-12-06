#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_tx_rate(void)
{
    uint32_t reg = *(volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x60u);
    return (reg >> 24) & 0x7fu;
}
