#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_freq_module_resetn(void);

/* The original leaves a0 unchanged. Model that register explicitly at the ABI boundary. */
uint32_t phy_freq_module_resetn_impl(uint32_t incoming_a0)
    __asm__("phy_freq_module_resetn")
    __attribute__((section(".iram1")));

uint32_t phy_freq_module_resetn_impl(uint32_t incoming_a0)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(DR_REG_RTC_I2C_BASE + 0x130u);
    const uint32_t mask = UINT32_C(0x00020000);

    *reg = *reg & ~mask;
    *reg = *reg | mask;

    return incoming_a0;
}
