/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_i2c.o .iram1 ram_chip_i2c_writeReg. */
#include <stdint.h>

extern void **g_phyFuns;
extern void phy_i2c_enter_critical(void);
extern void phy_i2c_exit_critical(void);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef uint32_t (*save_fn)(void);
typedef uint32_t (*host_fn)(uint32_t);
typedef void (*restore_fn)(uint32_t);

/* The retail body returns with a2 still holding the address of the last function it called
 * through the table (slot 0x164).  `host` is not read. */
uint32_t ram_chip_i2c_writeReg(uint32_t block, uint32_t host, uint32_t reg, uint32_t value)
{
    uint32_t blk = (uint8_t)block;
    uint32_t cmd;
    uint32_t saved;
    volatile uint32_t *ctrl;
    restore_fn last;

    (void)host;
    saved = SLOT(0x160, save_fn)();
    phy_i2c_enter_critical();
    ctrl = (volatile uint32_t *)((SLOT(0x15c, host_fn)(blk) + 0x18003800) << 2);
    cmd = (((uint32_t)(uint8_t)reg << 8) | 0x05000000 | blk) | ((uint32_t)(uint8_t)value << 16);
    *ctrl = cmd;
    while (*ctrl & 0x02000000)
        ;
    phy_i2c_exit_critical();
    last = SLOT(0x164, restore_fn);
    last(saved);
    return (uint32_t)last;
}
