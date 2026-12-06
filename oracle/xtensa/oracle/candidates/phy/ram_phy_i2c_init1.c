/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * ram_phy_i2c_init1 (libphy.a phy_i2c.o, .iram1).  The retail body returns whatever slot pointer it
 * last called through a2: g_phyFuns+0x23c when the 0x194 read returns 0, else g_phyFuns+0x194. */
#include <stdint.h>
#include <string.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void phy_i2c_enter_critical(void);
extern void phy_i2c_exit_critical(void);
typedef void (*i2c_init_fn)(uint8_t *block, uint8_t *reg, uint8_t *data, uint8_t *host,
                            uint8_t *msb, uint8_t *lsb, uint32_t count, uint32_t flag);
typedef uint32_t (*i2c_read_mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*delay_fn)(uint32_t);

uint32_t ram_phy_i2c_init1(void)
{
    uint8_t block[10];
    uint8_t reg[10];
    uint8_t data[10];
    uint8_t host[10];
    uint8_t msb[10];
    uint8_t lsb[10];
    uint32_t hostid;
    i2c_read_mask_fn read_mask;
    void *last;
    int i;

    memset(block, 0, 10);
    memset(host, 0, 10);
    phy_i2c_enter_critical();

    for (i = 0; i < 10; i++) {
        block[i] = 107;
        data[i] = phy_param[189 + i];
        lsb[i] = phy_param[199 + i];
    }
    host[0] = 98; host[1] = 98; host[2] = 98; host[3] = 98; host[4] = 98;
    host[5] = 98; host[6] = 99; host[7] = 100; host[8] = 100; host[9] = 103;
    reg[0] = 1; reg[1] = 2; reg[2] = 3; reg[3] = 4; reg[4] = 5;
    reg[5] = 6; reg[6] = 7; reg[7] = 8; reg[8] = 10; reg[9] = 11;
    msb[0] = 3; msb[1] = 8; msb[2] = 10; msb[3] = 9; msb[4] = 4;
    msb[5] = 0; msb[6] = 1; msb[7] = 8; msb[8] = 4; msb[9] = 2;

    hostid = SLOT(0x158, uint32_t (*)(uint32_t))(107);
    REG(0x6000e048) = (((hostid >> 4) & 0x1fff) << 4) | (REG(0x6000e048) & 0xfffe000f);
    SLOT(0x180, i2c_init_fn)(block, reg, data, host, msb, lsb, 10, 0);
    REG(0x6000e048) = (REG(0x6000e048) & 0xfffe000f) | 0x1fe00;
    read_mask = SLOT(0x194, i2c_read_mask_fn);
    last = (void *)read_mask;
    if (read_mask(105, 0, 4, 3, 0) == 0) {
        delay_fn wait = SLOT(0x23c, delay_fn);
        wait(0x578);
        last = (void *)wait;
    }
    phy_i2c_exit_critical();
    return (uint32_t)(uintptr_t)last;
}
