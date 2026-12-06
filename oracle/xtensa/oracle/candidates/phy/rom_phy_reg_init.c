/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a rom_phy_reg_init. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t phy_param[];   /* word-aligned: halfword and word fields load at full width */
#define PP ((uint8_t *)phy_param)
typedef void (*fn_t)(void);

/* the retail body returns with a2 still holding the address of the last slot function it called */
uint32_t rom_phy_reg_init(void)
{
    fn_t last;

    SLOT(0xa4, fn_t)();
    SLOT(0xac, void (*)(uint32_t, uint32_t))(PP[0x1f6], PP[0x1f5]);
    SLOT(0x230, void (*)(uint32_t))(*(uint32_t *)&PP[212]);
    SLOT(0xb0, fn_t)();
    SLOT(0xb8, fn_t)();
    SLOT(0x9c, fn_t)();
    SLOT(0x134, void (*)(uint32_t))(1);
    SLOT(0x13c, fn_t)();
    SLOT(0x70, fn_t)();
    SLOT(0x284, fn_t)();
    SLOT(0x238, fn_t)();
    last = SLOT(0xb4, fn_t);
    last();
    return (uint32_t)last;
}
