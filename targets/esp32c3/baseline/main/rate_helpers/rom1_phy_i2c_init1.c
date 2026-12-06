/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

extern void phy_i2c_enter_critical(void) __attribute__((weak));

/* Model the raw a0 value across these calls on RV32. */
extern uint32_t phy_i2c_exit_critical(uint32_t) __attribute__((weak));
extern uint32_t rom_i2c_sar2_init_code(uint32_t);

typedef union {
    struct {
        uint32_t first;
        uint32_t second;
        uint16_t last;
    } words;
    uint8_t bytes[10];
} i2c_init_column;

typedef uint32_t (*get_control_fn)(uint32_t);
typedef void (*apply_columns_fn)(uint8_t *, uint8_t *, uint8_t *,
                                 uint8_t *, uint8_t *, uint8_t *,
                                 uint32_t, uint32_t);
typedef uint32_t (*read_field_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);

__attribute__((section(".iram1")))
uint32_t rom1_phy_i2c_init1(void)
{
    i2c_init_column columns[6];
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)ANA_CONFIG2_REG;
    struct phy_funcs *table;
    uint32_t value;
    uint32_t old;
    apply_columns_fn apply;

    phy_i2c_enter_critical();

    columns[0].words.first  = 0x6b6b6b6bu;
    columns[0].words.second = 0x6b6b6b6bu;
    columns[0].words.last   = 0x6b6bu;

    columns[1].words.first  = 0x04030201u;
    columns[1].words.second = 0x08070605u;
    columns[1].words.last   = 0x0b0au;

    columns[3].words.first  = 0x62626262u;
    columns[3].words.second = 0x64636262u;
    columns[3].words.last   = 0x6764u;

    columns[4].words.first  = 0x090a0803u;
    columns[4].words.second = 0x08010004u;
    columns[4].words.last   = 0x0204u;

    for (unsigned i = 0; i < 10; ++i)
        columns[2].bytes[i] = PHY_PARAM_BYTES[189 + i];
    for (unsigned i = 0; i < 10; ++i)
        columns[5].bytes[i] = PHY_PARAM_BYTES[199 + i];

    table = g_phyFuns;
    value = ((get_control_fn)table->get_i2c_mst0_mask)(107u);

    old = *control;
    table = *(struct phy_funcs *volatile *)&g_phyFuns;
    apply = (apply_columns_fn)((void *volatile *)table)[105];
    *control = (old & 0xfffe000fu) | (value & 0x0001fff0u);

    apply(columns[0].bytes, columns[1].bytes, columns[2].bytes,
          columns[3].bytes, columns[4].bytes, columns[5].bytes, 10u, 0u);

    old = *control;
    *control = (old & 0xfffe000fu) | 0x0001fe00u;

    table = g_phyFuns;
    value = ((read_field_fn)table->i2c_read_mask)(
        PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SAR2_INITIAL_CODE_HIGH_ADDR));
    if (value == 0u)
        value = rom_i2c_sar2_init_code(1400u);

    return phy_i2c_exit_critical(value);
}
