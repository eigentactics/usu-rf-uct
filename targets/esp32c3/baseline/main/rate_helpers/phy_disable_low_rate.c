#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_disable_low_rate(void);

/* The original leaves a0 untouched. Use an ABI-level argument to
   capture the incoming a0 while exporting the requested symbol. */
uint32_t phy_disable_low_rate_entry(uint32_t incoming_a0)
    __asm__("phy_disable_low_rate");

uint32_t phy_disable_low_rate_entry(uint32_t incoming_a0)
{
    volatile uint32_t *const reg_c860 =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x60u);
    volatile uint32_t *const reg_c87c =
        (volatile uint32_t *)(uintptr_t)(PHY_BRX_BASE + 0x7cu);

    *reg_c860 = *reg_c860 & UINT32_C(0xfffffbff);
    *reg_c860 = *reg_c860 & UINT32_C(0xfffff7ff);
    *reg_c87c = *reg_c87c & UINT32_C(0xfffff7ff);

    return incoming_a0;
}
