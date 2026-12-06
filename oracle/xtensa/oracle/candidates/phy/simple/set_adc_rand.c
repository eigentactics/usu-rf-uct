/* Simplified from candidates/phy/set_adc_rand.c (eeba3971c): frame-layout workarounds removed: the struct placing the
 * two DCO tables at sp+0 and sp+8; they are two separate local arrays. */
/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_basic.o .text.set_adc_rand. */
#include <stdint.h>

extern uint8_t rodata[]; /* the retail body's 8-byte .rodata table: four halfwords */
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void pbus_rx_dco_cal(uint32_t period, uint16_t *dco, uint32_t n, uint32_t a, uint32_t b);

#define REG32(addr) (*(volatile uint32_t *)(addr))

typedef uint32_t (*word_fn)(uint32_t);
typedef uint32_t (*void_fn)(void);
typedef void (*dco_fn)(uint16_t *);
typedef void (*two_fn)(uint32_t, uint32_t, uint32_t);

/* Enabling forces slots 0x48/0x44 on, sets the ADC dither bits, writes the DCO table through slot 0x1cc
 * and runs the RX DCO calibration on a second copy of the table.  Disabling releases the forces.
 * Slots called without arguments of their own receive whatever a10 held: the previous call's result. */
void set_adc_rand(uint32_t enable)
{
    const uint16_t *table = (const uint16_t *)rodata;
    uint8_t en = (uint8_t)enable;
    uint16_t pbus[4], cal[4];
    uint16_t t0 = table[0], t1 = table[1], t2 = table[2], t3 = table[3];
    uint32_t r;

    cal[0] = t0;
    cal[1] = t1;
    cal[2] = t2;
    cal[3] = t3;
    if (en == 0) {
        r = SLOT(0x1bc, void_fn)();
        SLOT(0x1b4, word_fn)(r);
        SLOT(0x48, word_fn)(en);
        SLOT(0x44, word_fn)(en);
        return;
    }
    SLOT(0x48, word_fn)(1);
    r = SLOT(0x44, word_fn)(1);
    REG32(0x60008034) |= 0xf8000000;
    REG32(0x60006110) |= 0x01000000;
    SLOT(0x1b0, word_fn)(r);
    pbus[0] = t0;
    pbus[1] = t1;
    pbus[2] = t2;
    pbus[3] = t3;
    SLOT(0x1cc, dco_fn)(pbus);
    SLOT(0x1c0, word_fn)(0);
    SLOT(0x1a8, two_fn)(0, 1, 0);
    pbus_rx_dco_cal(4000, cal, 10, 0, 0);
}
