/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_rfpll.o .text.rfpll_cap_init_cal. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define I2C_WRITE_MASK SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))
#define I2C_READ SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))
#define SET_PLL_CAP SLOT(0x20c, void (*)(uint32_t))

extern uint32_t read_pll_cap(void);
extern void ets_delay_us(uint32_t us);

/* Sweep the PLL cap code downward (cap .. cap-9) and then upward (cap+1 .. cap+10), averaging
 * every code whose lock flags (i2c 98/12 bits 2..3) read clear; a pass ends at the first
 * failing code once any code has passed.  Programs the average (or the start cap if none). */
void rfpll_cap_init_cal(void)
{
    uint16_t cap = (uint16_t)read_pll_cap();
    uint32_t mirror;
    uint16_t start, stop, sum = 0, c, code;
    uint8_t n = 0, pass = 0;
    uint32_t result;

    I2C_WRITE_MASK(98, 1, 11, 6, 6, 1);
    mirror = (uint32_t)(uint16_t)(cap << 1) + 1;
    start = (uint16_t)(cap + 1);
    stop = (uint16_t)(cap + 11);

    for (;;) {
        c = start;
        do {
            code = pass ? c : (uint16_t)(mirror - c);
            SET_PLL_CAP(code);
            ets_delay_us(20);
            if (((I2C_READ(98, 1, 12) >> 2) & 3) == 0) {
                sum = (uint16_t)(code + sum);
                n++;
            } else if (n != 0) {
                break;
            }
            c++;
        } while (c != stop);
        pass++;
        if (pass == 2)
            break;
    }

    result = cap;
    if (n != 0)
        result = (uint32_t)((int32_t)sum / (int32_t)n);
    SET_PLL_CAP(result);
    ets_delay_us(5);
}
