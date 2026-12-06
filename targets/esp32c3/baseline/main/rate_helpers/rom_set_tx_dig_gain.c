#include <stdint.h>
#include "phy/regs.h"

uint32_t rom_set_tx_dig_gain(uint32_t enable, uint32_t gain)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)DR_REG_FE_BASE;
    volatile uint32_t *const gain_reg =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x88u);
    uint32_t value = *control;

    if (enable != 0u) {
        *control = value & 0xfbffffffu;
        value = *gain_reg;
        *gain_reg = (value & 0xffff00ffu) | ((gain & 0xffu) << 8);
    } else {
        *control = value | 0x04000000u;
        value = *gain_reg;
        *gain_reg = value & 0xffff00ffu;
    }

    return enable;
}
