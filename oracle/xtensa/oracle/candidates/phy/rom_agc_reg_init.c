/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns the last value it wrote */
uint32_t rom_agc_reg_init(uint32_t a, uint32_t b)
{
    uint8_t x = (uint8_t)a;
    uint32_t step = (uint32_t)(x - 3) & 0x7f;
    uint32_t value;

    REG(0x6001c13c) = (REG(0x6001c13c) & 0xfe03ffff) | (step << 18);
    REG(0x6001c094) = (REG(0x6001c094) & 0xfffffe03) | (step << 2);
    REG(0x6001c0a4) = ((uint32_t)(uint8_t)b << 15) | 0x2346;
    REG(0x6001c02c) = (((uint32_t)x << 8) & 0xcd007f00) | (REG(0x6001c02c) & 0x007f80ff) | 0x32800000;
    REG(0x6001c02c) &= 0xff7fffff;
    value = (REG(0x6001c05c) & 0xfff80000) | 0xbb8;
    REG(0x6001c05c) = value;
    return value;
}
