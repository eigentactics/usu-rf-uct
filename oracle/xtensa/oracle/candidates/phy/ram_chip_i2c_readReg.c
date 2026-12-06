/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * ram_chip_i2c_readReg (libphy.a phy_i2c.o, .iram1). */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void phy_i2c_enter_critical(void);
extern void phy_i2c_exit_critical(void);

uint32_t ram_chip_i2c_readReg(uint32_t block, uint32_t host, uint32_t reg)
{
    uint8_t blk = (uint8_t)block;
    uint8_t r = (uint8_t)reg;
    uint32_t saved, hostid, base, value;

    (void)host;
    saved = SLOT(0x160, uint32_t (*)(void))();
    phy_i2c_enter_critical();
    hostid = SLOT(0x154, uint32_t (*)(uint32_t))(blk);
    base = SLOT(0x15c, uint32_t (*)(uint32_t))(blk);
    value = SLOT(0x168, uint32_t (*)(uint32_t, uint32_t, uint32_t, uint32_t))(blk, hostid, base, r);
    phy_i2c_exit_critical();
    SLOT(0x164, void (*)(uint32_t))(saved);
    return value;
}
