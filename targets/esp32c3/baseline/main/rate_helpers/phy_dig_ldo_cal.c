/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"
extern void ets_delay_us(uint32_t);
extern int phy_printf(const char *, ...);

uint32_t phy_dig_ldo_cal(void);

typedef void (*i2c_write_mask_fn)(uint8_t, uint8_t, uint8_t,
                                  uint8_t, uint8_t, uint8_t);
typedef uint32_t (*adc_read_fn)(uint32_t);

static uint32_t dig_ldo_cal_impl(uint32_t debug, uint32_t entry_s10)
    __asm__("phy_dig_ldo_cal_impl") __attribute__((used, noinline));

/*
 * The original tests entry a0 even though the declared prototype has no
 * arguments. Its all-steps debug path also reads the low half of saved s10
 * as an eleventh sample. Capture both registers before any C prologue.
 */
__asm__(
    ".pushsection .text.phy_dig_ldo_cal,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl phy_dig_ldo_cal\n"
    ".type phy_dig_ldo_cal, @function\n"
    "phy_dig_ldo_cal:\n"
    "mv a1, s10\n"
    "tail phy_dig_ldo_cal_impl\n"
    ".size phy_dig_ldo_cal, .-phy_dig_ldo_cal\n"
    ".popsection\n"
);

static uint32_t dig_ldo_cal_impl(uint32_t debug, uint32_t entry_s10)
{
    uint32_t raw = (uint32_t)PHY_PARAM_BYTES[0xde]
                 | ((uint32_t)PHY_PARAM_BYTES[0xdf] << 8);
    uint16_t threshold = (uint16_t)((raw * 111u) / 98u);
    uint16_t samples[11];
    unsigned step;
    uint8_t code;

    samples[10] = (uint16_t)entry_s10;

    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SARADC_ENT_RTC_ADDR), 1);
    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SARADC_DTEST_RTC_ADDR), 2);

    for (step = 0; step < 10; ++step) {
        uint16_t sum = 0;

        code = (uint8_t)(step + 20);
        ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(
            PHY_I2C_FIELD(I2C_DIG_REG, I2C_DIG_REG_EXT_DIG_DREG), code);
        ets_delay_us(100);

        for (unsigned n = 0; n < 4; ++n)
            sum = (uint16_t)(sum + ((adc_read_fn)g_phyFuns->get_sar2_vol)(3));

        samples[step] = (uint16_t)(sum >> 2);
        if (samples[step] > threshold)
            break;
    }

    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SARADC_ENT_RTC_ADDR), 0);
    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(
        PHY_I2C_FIELD(I2C_SAR_ADC, ADC_SARADC_DTEST_RTC_ADDR), 0);

    if (debug != 0) {
        for (unsigned i = 0; i <= step; ++i)
            phy_printf("ldo_cal: %d,%d,%d\n",
                       (int)i + 20, (int)samples[i], (int)threshold);
    }

    return code;
}
