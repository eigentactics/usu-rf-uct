/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_rx_gain.o .text.set_rx_gain_param. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define REG32(addr) (*(volatile uint32_t *)(addr))
extern void set_rx_gain_cal_iq(uint32_t mode, uint32_t n, uint8_t *table, uint32_t mode2);
extern void set_rx_gain_cal_dc(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint8_t *dc0, uint8_t *dc1,
                               uint8_t *dc2, uint32_t e, uint32_t f, uint32_t g);

typedef uint32_t (*void_fn)(void);
typedef uint32_t (*word_fn)(uint32_t);
typedef uint32_t (*get_fn)(uint32_t, uint32_t);
typedef void (*set_fn)(uint32_t, uint32_t, uint32_t);

#define CAL_FLAGS (*(uint32_t *)(phy_param + 0x120))

void set_rx_gain_param(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3, uint32_t arg4, uint32_t arg5)
{
    uint8_t mode = (uint8_t)arg0;
    uint32_t k = mode == 0 ? 4 : 0;
    uint32_t n = mode == 0 ? 14 : 0;
    uint8_t last = (uint8_t)arg5;
    uint32_t r;

    (void)arg1;
    (void)arg3;
    (void)arg4;
    REG32(0x60006110) |= 0x4000;
    REG32(0x60006110) |= 0x8000;
    SLOT(0x1b0, void_fn)();
    SLOT(0x1c0, word_fn)(0);
    if (mode != 0) {
        r = SLOT(0x1ac, get_fn)(1, 1);
        SLOT(0x1a8, set_fn)(1, 1, (uint16_t)(r | 2));
    } else if ((CAL_FLAGS & 0x400) == 0) {
        set_rx_gain_cal_iq(mode, 128, phy_param + 0x150, mode);
        CAL_FLAGS |= 0x400;
    }
    REG32(0x6000607c) &= 0xf7ffffff;
    SLOT(0x1c0, word_fn)(0);
    if (mode != 0) {
        r = SLOT(0x1ac, get_fn)(1, 1);
        SLOT(0x1a8, set_fn)(1, 1, (uint16_t)(r | 2));
        SLOT(0x1a8, set_fn)(4, 2, 0);
        set_rx_gain_cal_dc(1, 0, 1, arg2, phy_param + 0x248, phy_param + 0x290, phy_param + 0x210, last, k, n);
    } else {
        set_rx_gain_cal_dc(mode, mode, 3, arg2, phy_param + 0x248, phy_param + 0x290, phy_param + 0x210, last, k,
                           n);
    }
    REG32(0x60006110) &= 0xffff7fff;
    if (mode != 0)
        SLOT(0x1a8, set_fn)(4, 2, 0);
    r = SLOT(0x1c0, word_fn)(0);
    SLOT(0x1b4, word_fn)(r);
}
