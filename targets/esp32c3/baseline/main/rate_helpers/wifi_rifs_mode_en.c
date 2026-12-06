#include <stdint.h>
#include "phy/regs.h"

uint32_t wifi_rifs_mode_en(uint32_t mode)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0xf4u);
    uint32_t value = *reg;
    uint32_t enabled = mode & 1u;

    *reg = (value & ~1u) | enabled;
    return enabled;
}
