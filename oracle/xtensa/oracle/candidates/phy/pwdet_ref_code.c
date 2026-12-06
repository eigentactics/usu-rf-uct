/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint16_t phy_param[];
extern void start_tx_tone_step(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f);
extern uint32_t get_tone_sar_dout(uint32_t count);

/* the retail body returns with a2 still holding the register address */
uint32_t pwdet_ref_code(uint32_t input)
{
    uint16_t code;

    start_tx_tone_step(1, 128, (uint8_t)input, 0, 0, 0);
    REG(0x6000e05c) &= 0xffff0000;
    code = (uint16_t)get_tone_sar_dout(4);
    phy_param[109] = code;
    REG(0x6000e05c) = (REG(0x6000e05c) & 0xffff0000) | 0x5555;
    code = (uint16_t)get_tone_sar_dout(4);
    phy_param[110] = code;
    REG(0x6000e05c) = (REG(0x6000e05c) & 0xffff0000) | 0xaaaa;
    return 0x6000e05c;
}
