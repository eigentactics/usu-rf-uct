/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
typedef uint16_t __attribute__((may_alias)) half_t;
extern void correct_rfpll_offset(int32_t offset, uint32_t mode, uint8_t *out);
extern void wait_freq_set_busy(void);
extern void ets_delay_us(uint32_t us);
extern uint32_t read_pll_cap(void);

void set_chan_freq_sw_start(uint32_t channel, uint32_t arg1, uint32_t arg2)
{
    uint8_t ch = (uint8_t)channel;
    uint8_t tries = 3;

    REG(0x6000e0c4) &= 0xfffffeff;
    correct_rfpll_offset((int16_t)arg1, (uint8_t)arg2, PB + 0xe2);
    REG(0x6000e150) = (REG(0x6000e150) & 0xf00fffff) | ((uint32_t)ch << 20);
    REG(0x6000e0c4) = (REG(0x6000e0c4) & 0xffffff00) | (uint8_t)(ch << 1);
    do {
        wait_freq_set_busy();
        REG(0x6000e0c4) |= 0x100;
        REG(0x6000e0c4) &= 0xfffffeff;
        ets_delay_us(1);
        wait_freq_set_busy();
        if (ch == ((REG(0x6000e170) >> 17) & 0x7f))
            break;
    } while (--tries);
    *(half_t *)(PB + 682) = (uint16_t)read_pll_cap();
}
