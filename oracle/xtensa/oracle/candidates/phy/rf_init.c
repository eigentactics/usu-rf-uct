/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .text.rf_init. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
extern uint8_t rodata[];   /* retail static storage: .rodata of phy_init.o (36 bytes) */
extern void get_chip_version(void);
extern void bias_reg_set(uint32_t en);
extern void i2c_bbpll_set(void);
extern void phy_freq_module_resetn(void);
extern void tsens_read_init_new(uint32_t a, uint32_t b);
extern void phy_get_i2c_data(void);
extern void rc_cal(void);
extern void phy_i2c_init2(void);
extern void set_chan_freq_hw_init(uint32_t a, uint32_t b);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*void_fn)(void);
typedef void (*arg_fn)(uint32_t);
typedef void (*dco_fn)(uint16_t *);

#define RF_CTRL_REG (*(volatile uint32_t *)0x60006110)

void rf_init(void)
{
    const uint16_t *dco_init = (const uint16_t *)(rodata + 0x1c);
    uint16_t dco[4];

    get_chip_version();
    SLOT(0x240, arg_fn)(1);
    bias_reg_set(1);
    SLOT(0x1d8, void_fn)();
    i2c_bbpll_set();
    phy_freq_module_resetn();
    SLOT(0xa0, void_fn)();
    SLOT(0xa8, void_fn)();
    tsens_read_init_new(1, phy_param[170]);
    SLOT(0x13c, void_fn)();
    SLOT(0x22c, void_fn)();
    RF_CTRL_REG = RF_CTRL_REG & 0xfffffcff;
    SLOT(0x1b0, void_fn)();
    dco[0] = dco_init[0];
    dco[1] = dco_init[1];
    dco[2] = dco_init[2];
    dco[3] = dco_init[3];
    SLOT(0x1cc, dco_fn)(dco);
    SLOT(0x1c4, void_fn)();
    SLOT(0x1bc, void_fn)();
    SLOT(0x1b4, void_fn)();
    phy_get_i2c_data();
    SLOT(0x254, void_fn)();
    rc_cal();
    phy_i2c_init2();
    set_chan_freq_hw_init(2, 4);
}
