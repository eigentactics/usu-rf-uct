#include <stdint.h>
#include "phy/regs.h"

uint32_t ant_btrx_cfg(uint32_t enable, uint32_t config, uint32_t value)
{
    volatile uint32_t *const reg_6001c11c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x11cu);
    volatile uint32_t *const reg_600060b8 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xb8u);
    volatile uint32_t *const reg_600060bc =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0xbcu);
    uint32_t reg;
    uint32_t result;

    reg = *reg_6001c11c;
    *reg_6001c11c = (reg & ~8u) | ((enable << 3) & 8u);

    reg = *reg_600060b8;
    *reg_600060b8 = (reg & 0xffff00ffu) | (config << 8);

    reg = *reg_600060b8;
    result = 0xff00ffffu;
    *reg_600060b8 = (reg & result) | (config << 16);

    reg = *reg_600060b8;
    *reg_600060b8 = (reg & 0x00ffffffu) | (value << 24);

    reg = *reg_600060bc;
    *reg_600060bc = (reg & 0xffffff00u) | value;

    return result;
}
