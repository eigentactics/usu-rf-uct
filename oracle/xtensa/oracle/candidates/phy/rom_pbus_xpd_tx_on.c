/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a rom_pbus_xpd_tx_on. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint8_t rodata[];   /* retail static storage: .rodata (88 bytes); +0 holds the 4 DCO words */
typedef void (*pbus_set_t)(uint32_t, uint32_t, uint32_t);

uint32_t rom_pbus_xpd_tx_on(uint32_t arg0, uint32_t arg1)
{
    const uint16_t *dco_init = (const uint16_t *)rodata;
    uint16_t dco[4];
    uint32_t lo0 = arg0 & 0xffff;
    uint32_t lo1 = arg1 & 0xffff;

    dco[0] = dco_init[0];
    dco[1] = dco_init[1];
    dco[2] = dco_init[2];
    dco[3] = dco_init[3];
    SLOT(0x1cc, void (*)(uint16_t *))(dco);
    SLOT(0x1a8, pbus_set_t)(0, 1, 1);
    SLOT(0x1a8, pbus_set_t)(1, 1, 124);
    SLOT(0x1a8, pbus_set_t)(1, 2, lo1);
    SLOT(0x1a8, pbus_set_t)(4, 1, 127);
    SLOT(0x1a8, pbus_set_t)(5, 1, lo0);
    SLOT(0x1a8, pbus_set_t)(4, 2, 0);
    return lo0;
}
