/*
 * ESP32-C3 peripheral addresses used by the libphy reconstructions.
 *
 * Names and values are copied from ESP-IDF v6.1.1 components/soc/esp32c3:
 * register/soc/reg_base.h (DR_REG_*_BASE), include/soc/regi2c_defs.h
 * (I2C_MST_ANA_CONF0_REG, ANA_CONFIG_REG, ANA_CONFIG2_REG), and the
 * register/soc/<peripheral>_reg.h and include/soc/fe_reg.h register and bit
 * names below.  The definitions are token-identical (BIT() as in
 * esp_bit_defs.h), so a file may also include the soc headers.
 *
 * The PHY blocks at 0x6001c000..0x6001cbff and 0x60011000/0x60011800 have
 * no soc/ definition.  Their bases are named below after the labels
 * phy_reg_check() prints for them ("agc", "bbtx", "brx", "btreg", "btagc");
 * registers inside them are written as base + offset.
 */
#ifndef PHY_REGS_H
#define PHY_REGS_H

#define DR_REG_FE_BASE                          0x60006000
#define DR_REG_RTCCNTL_BASE                     0x60008000
#define DR_REG_EFUSE_BASE                       0x60008800
#define DR_REG_RTC_I2C_BASE                     0x6000e000
#define DR_REG_NRX_BASE                         0x6001CC00
#define DR_REG_BB_BASE                          0x6001D000
#define DR_REG_SYSCON_BASE                      0x60026000
#define DR_REG_APB_SARADC_BASE                  0x60040000
#define DR_REG_SYSTEM_BASE                      0x600c0000

/* phy_reg_check() dump labels; no soc/ name. */
#define PHY_BTREG_BASE                          0x60011000
#define PHY_BTAGC_BASE                          0x60011800
#define PHY_AGC_BASE                            0x6001c000
#define PHY_BBTX_BASE                           0x6001c400
#define PHY_BRX_BASE                            0x6001c800

#ifndef BIT
#define BIT(nr)                 (1UL << (nr))
#endif

#define I2C_MST_ANA_CONF0_REG  0x6000E040
#define ANA_CONFIG_REG  0x6000E044
#define ANA_CONFIG2_REG  0x6000E048

/* include/soc/fe_reg.h */
#define FE_GEN_CTRL (DR_REG_FE_BASE + 0x0090)

/* register/soc/rtc_cntl_reg.h */
#define RTC_CNTL_OPTIONS0_REG          (DR_REG_RTCCNTL_BASE + 0x0000)
#define RTC_CNTL_BB_I2C_FORCE_PU  (BIT(7))
#define RTC_CNTL_ANA_CONF_REG          (DR_REG_RTCCNTL_BASE + 0x0034)
#define RTC_CNTL_PLL_I2C_PU  (BIT(31))
#define RTC_CNTL_CKGEN_I2C_PU  (BIT(30))
#define RTC_CNTL_RFRX_PBUS_PU  (BIT(28))
#define RTC_CNTL_TXRF_I2C_PU  (BIT(27))

/* register/soc/efuse_reg.h */
#define EFUSE_RD_MAC_SPI_SYS_0_REG (DR_REG_EFUSE_BASE + 0x44)
#define EFUSE_RD_MAC_SPI_SYS_1_REG (DR_REG_EFUSE_BASE + 0x48)

/* register/soc/syscon_reg.h */
#define SYSCON_WIFI_BB_CFG_REG          (DR_REG_SYSCON_BASE + 0x00C)
#define SYSCON_WIFI_BB_CFG_2_REG          (DR_REG_SYSCON_BASE + 0x010)

/* register/soc/apb_saradc_reg.h */
#define APB_SARADC_APB_TSENS_CTRL_REG          (DR_REG_APB_SARADC_BASE + 0x058)
#define APB_SARADC_TSENS_PU  (BIT(22))
#define APB_SARADC_TSENS_PU_S  22
#define APB_SARADC_TSENS_OUT  0x000000FF
#define APB_SARADC_APB_TSENS_CTRL2_REG          (DR_REG_APB_SARADC_BASE + 0x05C)
#define APB_SARADC_TSENS_CLK_SEL  (BIT(15))

/* register/soc/system_reg.h */
#define SYSTEM_PERIP_CLK_EN1_REG          (DR_REG_SYSTEM_BASE + 0x014)
#define SYSTEM_TSENS_CLK_EN  (BIT(10))
#define SYSTEM_PERIP_RST_EN1_REG          (DR_REG_SYSTEM_BASE + 0x01C)
#define SYSTEM_TSENS_RST  (BIT(10))

/*
 * Analog (regi2c) blocks, from include/soc/regi2c_bbpll.h, regi2c_bias.h,
 * regi2c_dig_reg.h, regi2c_lp_bias.h and regi2c_saradc.h.  libphy reaches
 * them through the g_phyFuns i2c_read/i2c_write/i2c_read_mask/
 * i2c_write_mask slots (esp_rom_regi2c.h argument order); only the fields
 * those calls use are copied.
 */
#define I2C_BBPLL           0x66
#define I2C_BBPLL_HOSTID    0
#define I2C_BBPLL_DIV_ADC        4
#define I2C_BBPLL_DIV_ADC_MSB    3
#define I2C_BBPLL_DIV_ADC_LSB    2
#define I2C_BBPLL_EN_USB        5
#define I2C_BBPLL_EN_USB_MSB    7
#define I2C_BBPLL_EN_USB_LSB    7
#define I2C_BBPLL_BBADC_DELAY2 9
#define I2C_BBPLL_BBADC_DELAY2_MSB 3
#define I2C_BBPLL_BBADC_DELAY2_LSB 2
#define I2C_BBPLL_BBADC_DVDD 9
#define I2C_BBPLL_BBADC_DVDD_MSB 5
#define I2C_BBPLL_BBADC_DVDD_LSB 4
#define I2C_BBPLL_BBADC_DCUR 10
#define I2C_BBPLL_BBADC_DCUR_MSB 1
#define I2C_BBPLL_BBADC_DCUR_LSB 0

#define I2C_BIAS            0X6A
#define I2C_BIAS_HOSTID     0

#define I2C_DIG_REG 0x6D
#define I2C_DIG_REG_HOSTID 0
#define I2C_DIG_REG_EXT_DIG_DREG    6
#define I2C_DIG_REG_EXT_DIG_DREG_MSB    4
#define I2C_DIG_REG_EXT_DIG_DREG_LSB    0

#define I2C_ULP 0x61
#define I2C_ULP_HOSTID 0
#define I2C_ULP_OCODE 4
#define I2C_ULP_IR_FORCE_CODE 5
#define I2C_ULP_IR_FORCE_CODE_MSB 6
#define I2C_ULP_IR_FORCE_CODE_LSB 6
#define I2C_ULP_EXT_CODE 6

#define I2C_SAR_ADC            0X69
#define I2C_SAR_ADC_HOSTID     0
#define ADC_SAR2_INITIAL_CODE_HIGH_ADDR 0x4
#define ADC_SAR2_INITIAL_CODE_HIGH_ADDR_MSB 0x3
#define ADC_SAR2_INITIAL_CODE_HIGH_ADDR_LSB 0x0
#define ADC_SAR2_INITIAL_CODE_LOW_ADDR  0x3
#define ADC_SARADC_DTEST_RTC_ADDR 0x7
#define ADC_SARADC_DTEST_RTC_ADDR_MSB 1
#define ADC_SARADC_DTEST_RTC_ADDR_LSB 0
#define ADC_SARADC_ENT_RTC_ADDR 0x7
#define ADC_SARADC_ENT_RTC_ADDR_MSB 3
#define ADC_SARADC_ENT_RTC_ADDR_LSB 3
#define I2C_SARADC_TSENS_DAC 0x6
#define I2C_SARADC_TSENS_DAC_MSB 3
#define I2C_SARADC_TSENS_DAC_LSB 0

/*
 * Leading arguments of a regi2c call, spelled the way ESP-IDF
 * regi2c_ctrl.h's REGI2C_READ/REGI2C_WRITE(_MASK) macros spell them:
 * PHY_I2C_REG gives (block, host_id, reg_add) and PHY_I2C_FIELD adds the
 * field's msb and lsb.
 */
#define PHY_I2C_REG(block, reg_add)   block, block##_HOSTID, reg_add
#define PHY_I2C_FIELD(block, reg_add) \
    block, block##_HOSTID, reg_add, reg_add##_MSB, reg_add##_LSB

#endif /* PHY_REGS_H */
