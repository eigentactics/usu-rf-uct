/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

typedef void (*i2c_write_mask_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
typedef uint32_t (*i2c_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

static uint32_t sar2_init_from_a0(uint32_t code)
    __asm__("sar2_init_from_a0") __attribute__((used, noinline));

static uint32_t sar2_init_from_a0(uint32_t code)
{
    i2c_write_mask_fn write_mask = (i2c_write_mask_fn)g_phyFuns->i2c_write_mask;
    write_mask(PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SAR2_INITIAL_CODE_HIGH_ADDR), code >> 8);

    i2c_write_fn write = (i2c_write_fn)g_phyFuns->i2c_write;
    return write(PHY_I2C_REG(I2C_SAR_ADC, ADC_SAR2_INITIAL_CODE_LOW_ADDR), code & 0xffu);
}

/* The binary consumes incoming a0 despite the parameterless declaration. */
__attribute__((naked))
uint32_t rom_i2c_sar2_init_code(void)
{
    __asm__("tail sar2_init_from_a0");
}
