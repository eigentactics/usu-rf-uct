/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_init.o .iram1 ram_phy_wakeup_init. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
extern void bias_reg_set(uint32_t en);
extern void phy_freq_module_resetn(void);
extern void phy_set_tsens_power(uint32_t en);
extern void rx_11b_opt(uint32_t en);
extern void wait_freq_set_busy(void);
extern void phy_i2c_bbtop_wakeup(void);
extern void phy_wifi_enable_set(uint32_t en);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*void_fn)(void);
typedef void (*arg_fn)(uint32_t);
typedef uint32_t (*save_fn)(void);
typedef void (*i2c_write_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

#define RF_CTRL_REG (*(volatile uint32_t *)0x60006110)

void ram_phy_wakeup_init(void)
{
    uint32_t saved;

    saved = SLOT(0x160, save_fn)();
    SLOT(0x240, arg_fn)(1);
    bias_reg_set(1);
    phy_freq_module_resetn();
    SLOT(0x204, void_fn)();
    phy_set_tsens_power(1);
    RF_CTRL_REG = (RF_CTRL_REG & 0xfffffcff) | 0x200;
    SLOT(0x190, i2c_write_fn)(102, 0, 9, phy_param[209]);
    SLOT(0x190, i2c_write_fn)(102, 0, 10, phy_param[210]);
    SLOT(0xc8, void_fn)();
    SLOT(0xa8, void_fn)();
    SLOT(0x22c, void_fn)();
    SLOT(0x110, void_fn)();
    SLOT(0x224, arg_fn)((uint32_t)(phy_param + 0x1ba));
    SLOT(0x214, arg_fn)((uint32_t)(phy_param + 0x1aa));
    SLOT(0xc0, void_fn)();
    SLOT(0x13c, void_fn)();
    SLOT(0x1d8, void_fn)();
    SLOT(0x254, void_fn)();
    SLOT(0xcc, arg_fn)(phy_param[0x1f2]);
    SLOT(0x248, void_fn)();
    rx_11b_opt(1);
    SLOT(0x24c, arg_fn)(0);
    wait_freq_set_busy();
    phy_i2c_bbtop_wakeup();
    RF_CTRL_REG = RF_CTRL_REG & 0xfffffdff;
    SLOT(0x4, void_fn)();
    SLOT(0x200, void_fn)();
    SLOT(0x240, arg_fn)(0);
    if (phy_param[0x2a7] != 0)
        phy_wifi_enable_set(0);
    phy_param[0x2a3] = 0;
    phy_param[0x2a2] = 0;
    SLOT(0x164, arg_fn)(saved);
}
